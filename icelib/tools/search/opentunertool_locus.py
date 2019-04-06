'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy, time, math
#import adddeps
import opentuner
from types import NoneType

from opentuner.measurement import MeasurementInterface
from opentuner.search.manipulator import ConfigurationManipulator,\
BooleanParameter, PowerOfTwoParameter, EnumParameter
from opentuner import IntegerParameter, PermutationParameter
from opentuner import Result

from icelib.backend.codegen import CodeGen
#from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo, Boolean, Enum
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall
from icelib.tools.toolinterface import AbstractTool
from icelib.tools.opts.opttoolinterface import AbstractOptTool
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitorWScope
from icelib.util.misc import getDynClass, getOptClass, getToolClass,\
unwindBackup, getTimingFunc
from searchtoolinterface import AbstractSearchTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX
from icelib.util.exceptions import OptimizationError
from icelib.backend.interpreter import topblkinterpreter

import icelib.tools.search.searchbase as searchbase
import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)

#logice = logging.getLogger("OpenTunerToolLocus")
logice = logging.getLogger(__name__)

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    TIME_CHK = 'checkcmd'
    TIME_RUN = 'runcmd'
    TIME_BLD = 'buildcmd'
    TIME_GEN = 'gencode'
    TIME_SRCH = 'search'

    def __init__(self, iceargs): 
        self.iceargs = iceargs
        self.parsedsrcfiles = None
        self.optuni = None

        AbstractSearchTool.__init__(self, "OpenTuner")

        self.timing = {OpenTunerTool.TIME_GEN:[], 
                        OpenTunerTool.TIME_CHK:[], 
                        OpenTunerTool.TIME_RUN:[], 
                        OpenTunerTool.TIME_BLD:[], 
                        OpenTunerTool.TIME_SRCH:[]}

        logice.info("Number of tests: %d",self.iceargs.ntests)

        argparser_opentu = opentuner.default_argparser()
        self.otargs = argparser_opentu.parse_args(
                ['--no-dups','--test-limit',str(self.iceargs.ntests),'--parallelism','1'])
#                '--results-log-details','./opentuner-log-details-'+self.iceargs.suffixinfo])

        MeasurementInterface.__init__(self, self.otargs)

        # Roof limit: number of times of the fastest experiment so far0
        self.timeoutfactor = 3
        # Elapsed total time of fastest experiment
        self.elapsedmin = None
        # Metric time of the fastest experiment
        self.metricmin = float("inf")

        self.finalresult = None
        self.cfgsexecuted = 0
        self.cfgsinvalid = 0
        self.cfgid = -1
        # id map between OpenTuner conf id and this class id
        self.idsmap = {}

        # OpenTuner was returning weird error messages when passing the 
        # ToolSpec object. So I pass the a string in place save the ToolSpec 
        # obj in this dict.
        self.otparamdict = {}

    @staticmethod
    def _buildSearchNodes(ent, searchnodes):
         for ty in OrBlock, OptionalStmt,\
                OrStmt, SearchEnum,\
                SearchPerm, \
                SearchPowerOfTwo:

            visitor = GenericVisitorWScope(ty)
            visitor.visit(ent)
            dictid = {n.id:(p,n,s) for p,n,s in visitor.values}
            searchnodes.update(dictid)
        #endfor ty
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        logice.debug("start")
        self.optuni = copy.deepcopy(inpoptuni)
        self.parsedsrcfiles = parsedsrcfiles
        self.orighashes = orighashes

        self.revertsearch = {}
        self.searchnodes = {}

        # Global scope added to the search space.
        OpenTunerTool._buildSearchNodes(self.optuni.topblk, self.searchnodes)

        # Add each CodeReg to the search space.
        for name, ent in self.optuni.iteritems():
            logice.debug("name: %s",name)
            OpenTunerTool._buildSearchNodes(ent, self.searchnodes)
        #endfor optuni

        #info = "\n".join([str(val[1].id)+" "+repr(val[1]) for key,val in
         #   self.searchnodes.iteritems()])
        logice.info("end. Searchable nodes:\n%s", searchbase.prettyprintcfg(self.searchnodes))

        self.__manipulator = ConfigurationManipulator()

        # nodes that do not have a range valid will be removed from the search dict.
        self.__removenodes = []

        for key, value in self.searchnodes.iteritems():
            p, node, nscope = value
            paramkey = str(node.id)
            if type(node) is OrBlock:
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    range(len(node.blocks))))
            elif type(node) is OptionalStmt:
                self.__manipulator.add_parameter(BooleanParameter(paramkey))
            elif type(node) is OrStmt:
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    range(len(node.stmts))))
            elif type(node) is SearchEnum:
                #print "###Param###",node.values, type(node.values)
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    range(len(node.values))))
            elif type(node) is SearchPerm:
                #print "###Param###",node.set.values, type(node.set.values)
                # node.rangeexpr is a ListMaker type. It is comprise Constant types. 
                # need the conversion.
                currlist = node.set
                if isinstance(node.set, ID):
                    currlist = optimizer.getListPerm(node, nscope)
                #print "View 2", currlist.values, type(currlist.values)
                _li = [it.value for it in currlist.values]
                #print "SearchPerm",_li
                self.__manipulator.add_parameter(PermutationParameter(paramkey,
                    _li))
            elif type(node) is SearchPowerOfTwo:
                # traverse AST get the max of all paths and put that value
                # during execution it will be curbed.
                _min = optimizer.calcFuncExprVal(node, nscope, min)
                _max = optimizer.calcFuncExprVal(node, nscope, max)

                if _min.value < _max.value:
                    self.__manipulator.add_parameter(PowerOfTwoParameter(paramkey,
                        _min.value, _max.value))
                else:
                    t = Constant(int, _min.value)
                    p.replace(node, t)
                    logice.warn("SearchPowerOfTwo {} min: {} max: {} set to {}".format(paramkey, _min.value, _max.value, t.value))
                    self.__removenodes.append(key)
                #endif
            elif type(node) is SearchInteger:
                _min = optimizer.calcFuncExprVal(node, nscope, min)
                _max = optimizer.calcFuncExprVal(node, nscope, max)

                if _min.value < _max.value:
                    self.__manipulator.add_parameter(IntegerParameter(paramkey,
                        _min.value, _max.value))
                else:
                    t = Constant(int, _min.value)
                    p.replace(node, t)
                    logice.warn("SearchInteger {} min: {} max: {} set to {}".format(paramkey, _min.value, _max.value, t.value))
                    self.__removenodes.append(key)
                #endif
            else:
                logice.error("Could not find the correct type for the node {}"
                    "!".format(node))

#        if self.optuni.search.buildoptions and 'params' in self.optuni.search.buildoptions:
#            params_dict = self.optuni.search.buildoptions['params']
            # Iterate over the params
#            for key, val in params_dict.iteritems(): 
#                self.__manipulator.add_parameter(IntegerParameter(key,val['min'],val['max']))

        if self.__removenodes:
            for n_id in self.__removenodes:
                if n_id in self.searchnodes:
                    del self.searchnodes[n_id]
                else:
                    raise RuntimeError("The node {} should be in searchnodes! Weird!".format(n_id))
                ##
            ##
        ##

        # Check if there is anything to search!
        if not self.__manipulator.params:
            return False
        else:
            logice.info("Search space size: {}".format(self.__manipulator.search_space_size()))
            return True

    def manipulator(self):
        return self.__manipulator

    def DEPRconvertDesiredResult(self, cfgint):
        logice.info("start")
        for key, val in self.searchnodes.iteritems():
            p, n, scope = val
            if n.id in cfgint:

                #self.convertdebug.write("### About to replace {} {}.\n".format(n.id,type(n)))
                #for ent in self.optuni.entities():
                    #ent.show(buf=self.convertdebug)

                # The OrBlock, OrStmt, SearchEnum replace by position given
                if type(n) is OrBlock or\
                    type(n) is OrStmt or\
                    type(n) is SearchEnum:
                    iternode = iter(n)
                    t = next(iternode)
                    for i in xrange(cfgint[n.id]):
                        t = next(iternode)
                    self.revertsearch[n.id] = t
                    #print "@@@ ***",t
                    #print "@@@ ---"
                    #print "$$$ ***",p
                    #print "$$$ ---"
                    p.replace(n, t)

                elif type(n) is OptionalStmt:
                    if cfgint[n.id]:
                        #get the stmt child of OptionalStmt
                        t = next(iter(n))
                        p.replace(n, t)
                    else:
                        t = Constant(NoneType, None)
                        p.replace(n, t)
                    self.revertsearch[n.id] = t

                elif isinstance(n, SearchPowerOfTwo):
                    t = Constant(int, cfgint[n.id])
                    p.replace(n, t)
                    self.revertsearch[n.id] = t

                elif isinstance(n, SearchPerm):
                    # Create a listmaker a convert the items to whatever type it is.
                    #print "convertDesiredResult", len(cfgint[n.id]), cfgint[n.id]
                    newlist = []
                    for el in cfgint[n.id]:
                        newlist.append(Constant(type(el),el))
                    t = ListMaker(newlist)
                    p.replace(n, t)
                    self.revertsearch[n.id] = t

                else:
                    raise RuntimeError("Type {} not identified.".format(repr(n)))
                #endif type

                #self.convertdebug.write("&&& Replaced {}\n".format(n.id))
                #for ent in self.optuni.entities():
                    #ent.show(buf=self.convertdebug)

            else:
                raise RuntimeError("Could not find in the cfg node id "
                    "{}.".format(n.id))
            #endif n.id
        #endfor p, n

    def _DEPRprettyprintcfg(self, cfg=None, sep=", "):
        ret = []
        localcfg = cfg or {}
        #print only the space
        for _id in sorted(self.searchnodes):
            p,n,s = self.searchnodes[_id]
            foundval = None
            if str(_id) in localcfg:
                rescfg = localcfg[str(_id)]
                foundval = str(rescfg)
                if isinstance(n, SearchEnum):
                    foundval = str(n.values[rescfg])

            if isinstance(p, AssignStmt):
                val = p.lvalue.name
            elif isinstance(n, OrStmt):
                val = "OrStmt"
            elif isinstance(n,OptionalStmt):
                val = "OptionalStmt"
            elif isinstance(n, OrBlock):
                val = "OrBlock"
            else:
                val = str(n)

            if foundval is not None:
                ret.append(str(_id)+": "+val+" = "+foundval)
            else:
                ret.append(str(_id)+": "+val)
        return sep.join(ret)

    def _DEPRrevert2origsearchnodes(self):
        logice.debug("Reverting optspace to the original state.")
        #self.convertdebug.write("=== Reverting \n".format())
        for _id in self.revertsearch:
            if _id in self.searchnodes:
                p, n, scope = self.searchnodes[_id]
                t = self.revertsearch[_id]
                #self.convertdebug.write("@@ {} -> {}\n".format(t.id,_id))
                #t.show(buf=self.convertdebug)
                p.replace(t, n)
            else:
                raise RuntimeError("{} id no find in original "
                        "searchnodes.".format(_id))
            #endif

        #for ent in self.optuni.entities():
        #    ent.show(buf=self.convertdebug)
        #self.convertdebug.write("=== End REVERTING \n".format())

        self.revertsearch.clear()

    def search(self, origmetric=None):
        srch_start = time.time()
        ret = self.search_construct(self, self, origmetric)

        srch_end = time.time()
        self.timing[OpenTunerTool.TIME_SRCH].append(srch_end - srch_start)

        searchbase.printTimingReport(self.timing)

        return ret
    #enddef

    @staticmethod
    def search_construct(miobj, optobj, origmetric):
        """miobj: is the MeasurementInterface object that will conduct the search.
           optobj: is the OpentTunerTool object responsible to convert and get results.
        """
        from opentuner.tuningrunmain import TuningRunMain
        optobj.origmetric = origmetric
        logice.info("Orig metric {}.".format(optobj.origmetric))

        searchobj = optobj.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        if prebuildcmd is not None and\
            optobj.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            logice.info("Pre-Building... {}".format(prebuildcmd))
            prebuildres = optobj.call_program(prebuildcmd)
            if prebuildres['returncode']:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(prebuildres['stdout'],prebuildres['stderr']))
                raise RuntimeError("Problems on Pre-buildcmd! Ending search...")
            #endif
        #endif

        # Opentuner adds their own handlers, which is not nice.
        # So, I save and add my handlers back.
        myhandlers = logging.getLogger().handlers
        savedhandlers = []
        for han in myhandlers:
            savedhandlers.append(han)

        optobj._trm = TuningRunMain(miobj, optobj.otargs)

        otunerhandlers = logging.getLogger().handlers
        for han in otunerhandlers:
            han.setLevel(logging.CRITICAL)

        #root = logging.getLogger()
        #root.setLevel(logging.DEBUG)

        for han in savedhandlers:
            logging.getLogger().addHandler(han)
            if optobj.iceargs.debug and \
                    han.level <= logging.DEBUG:
                han.setLevel(logging.DEBUG)

        #han.getLevel() <= logging.DEBUG:

        if optobj.iceargs.debug:
            logice.setLevel(logging.DEBUG)
        #print "logice level", logice.getEffectiveLevel()

        # Go for search!
        oh = optobj._trm.main()

        return optobj._trm
    #endif

    def save_final_config(self, configuration):
        best_result = self._trm.search_driver.best_result
        metric = best_result.time
        cfg    = configuration.data
        cfgotid = best_result.configuration_id

        logice.info("Final Best Result id: {} otid: {} metric: {} origmetric: {} "
                "speedup: {} cfgexec: {} cfgsinvalid: {} config: "
                "{}".format(
                    self.idsmap[cfgotid], cfgotid, metric,
                    None if self.origmetric is None else self.origmetric,
                    None if self.origmetric is None else self.origmetric/metric,
                    self.cfgsexecuted, self.cfgsinvalid,
                    searchbase.prettyprintcfg(self.searchnodes, cfg)))

        cfgint = {int(key):val for key, val in cfg.iteritems()}
        logice.info(cfgint)

        # Converts the final best result into self.optuni to be used later.
        # For instance, on saving the best_<something>.locus file.
        searchbase.convertDesiredResult(self.searchnodes, cfgint, self.revertsearch)
        self.finalresult = self.optuni
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        logice.debug("start")

        cfg = desired_result.configuration.data
        self.cfgid += 1
        cfg_idot = desired_result.configuration_id
        self.idsmap[cfg_idot] = self.cfgid

        # change back the key of the cfg to integer
        cfgint = {int(key):val for key, val in cfg.iteritems()}

        #print "input ", input
        logice.info("@@@ cfg_id: {} ot_id: {} -> {}".format(self.cfgid, cfg_idot, searchbase.prettyprintcfg(self.searchnodes, cfg)))
        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(self.searchnodes, cfgint)
        except Exception as e:
            # Code generation failed, go to next!
            self.cfgsinvalid += 1
            #logice.exception(e)
            logice.warn(e)
            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))
        #end except

        searchobj = self.optuni.search

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            #self.convertdebug.write("### Cfg {}.\n".format(cfg_id))
            #self.convertDesiredResult(cfgint)
            searchbase.convertDesiredResult(self.searchnodes, cfgint, self.revertsearch)

            ###
            # Evaluate the global scope.
            # before interpreting global scope need to add the global scope
            # search variables need to be added to global scope.
            topblkinterpreter(self.optuni.topblk)

            ###
            # Evaluate the search def block statements that may depend on the
            # global scope.
            localbuildcmd = searchobj.execute(searchobj.buildcmd)
            localruncmd = searchobj.execute(searchobj.runcmd)
            localcheckcmd = searchobj.execute(searchobj.checkcmd)
            #endfor

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))
            gencode_start = time.time()
            undoList = CodeGen.genCode(self.parsedsrcfiles, self.orighashes,
                    self.optuni, self.iceargs, self.cfgid)

            gencode_end = time.time()
            self.timing[OpenTunerTool.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            return Result(state='ERROR',time=float('inf'))

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        finally:
            #self._revert2origsearchnodes()
            searchbase.revert2origsearchnodes(self.searchnodes, self.revertsearch)
            logice.debug("Returned the optuni to original state.")
        #end try

        bld_start = time.time()
        OpenTunerTool.buildVariant(localbuildcmd, 
                self.iceargs.output, self.call_program)

        bld_end= time.time()
        self.timing[OpenTunerTool.TIME_BLD].append(bld_end - bld_start)

        # calc timeout value
        if self.iceargs.timeout and self.elapsedmin is not None:
            timeout = self.elapsedmin * self.timeoutfactor
            logice.info("Timeout (sec) on next assessment: {}".format(timeout))
        else:
            timeout = None
            logice.info("NO Timeout on next assessment!")
        #endif

        run_start = time.time()
        metric, runres = OpenTunerTool.assessVariant(localruncmd, self.iceargs.output, 
                                                self.iceargs.tfunc, self.call_program, 
                                                timeout)

        run_time = time.time() - run_start
        self.timing[OpenTunerTool.TIME_RUN].append(run_time)

        # calculation to update the max time of a an experiment(timeout)
        # the elapsedmin is taken from the fastest valid experiment
        if metric < self.metricmin:
            self.elapsedmin = run_time
            self.metricmin = metric
        #endif

        chk_start = time.time()
        ckretcode = None
        if not runres['timeout']:
            ckretcode,_ = searchbase.checkVariantResult(localcheckcmd,
                                                    self.call_program)
        #endif
        chk_end = time.time()
        self.timing[OpenTunerTool.TIME_CHK].append(chk_end - chk_start)

        # Number of configurations executed
        self.cfgsexecuted += 1

        searchbase.variantEpilog(undoList, self.iceargs.output,
                                    metric, self.origmetric,
                                    self.cfgid, ckretcode, self.searchnodes, cfgint,
                                    self.cfgsexecuted, searchbase.prettyprintcfg)

        if runres['timeout']:
            resobj = Result(time=float('inf'), state='TIMEOUT')
        else:
            resobj = Result(time=metric)
        #endif

        return resobj
    #end def

    @staticmethod
    def DEPRprintTimingReport(timedict):
        logice.info("Time Report:")
        for key, val in timedict.iteritems():
            if val:
                _sum = sum(val)
                _max = max(val)
                _min = min(val)
                _mean = _sum / len(val)
                _var = sum((xi - _mean) ** 2 for xi in val) / len(val)
                _stdev = math.sqrt(_var)
                logice.info("{} (seconds) = sum: {:.3f} max: {:.3f} min: {:.3f} mean: {:.3f} var: {:.3f} stddev: {:.3f}".format(key,
                    _sum, _max, _min, _mean, _var, _stdev))
            else:
                logice.info("{} (seconds) = no time measurements.".format(key))
            #endif
        #endfor
    #enddef

    @staticmethod
    def DEPRvariantEpilog(undoList, outputmode, metric, origmetric, cfg_id, ckretcode, cfg, cfgsexecuted, prettyprintcfg_fn):
        # Undo the if changes are in place for next tests.
        if outputmode == ICE_OUTPUT_MODE_INPLACE:
            logice.debug("undolist after each run: {}".format(undoList))
            for ud in undoList:
                unwindBackup(ud[1], ud[0])
            #endfor
        #endif

        logice.info("Run cfg_id: {} cfgexec: {} check: {} time: {} speedup: {} cc: {} cfg: {} ".format(cfg_id,
            cfgsexecuted, ckretcode,
            metric, None if origmetric is None else origmetric/metric,
            "X", prettyprintcfg_fn(cfg)))

        return cfgsexecuted
    #end def

    @staticmethod
    def DEPRcheckVariantResult(checkcmd, call_fn):
        ckretcode = None
        if checkcmd is not None:
            runck = call_fn(checkcmd)
            maxl = 15
            ckstdout = runck['stdout']
            ckstderr = runck['stderr']
            ckretcode = runck['returncode']
            logice.info("Checking retcode: {} {} stderr: {} stdout: {}".format(
                ckretcode, checkcmd,
                ckstdout[:maxl] + ".." if len(ckstdout) > maxl else ckstdout,
                ckstderr[:maxl] + ".." if len(ckstderr) > maxl else ckstderr))
        #endif
        return ckretcode
    #end def

    @staticmethod
    def assessVariant(runcmd, outputmode, tfunc, call_fn, timeout=None):
        metric = float('inf')
        #runresult = {'sdout': None, 'stderr': None, 'retcode': None, 'elapsed': 0.0}
        if runcmd is not None and outputmode != ICE_OUTPUT_MODE_STDOUT:
            ompth = os.getenv('OMP_NUM_THREADS', None)
            logice.info("Running... {} | Omp threads {}".format(runcmd, ompth))
            t0 = time.time()
            runresult = call_fn(runcmd, limit=timeout)
            t1 = time.time()
            stdout = runresult['stdout']
            stderr = runresult['stderr']
            elapsed = runresult['time']
            retcode = runresult['returncode']
            # if not killed (passed the timeout) and return code not 0, 
            # there was a problem.
            if not runresult['timeout'] and retcode:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(stdout,stderr))
                raise RuntimeError("Problems on runcmd! Ending search...")

            if runresult['timeout']:
                logice.warn("Process ran for too long.".format())
            elif stdout is not None and stderr is not None:
                # External function parse metric
                metric = searchbase.getMetricFromResult(stdout, stderr, tfunc)
            #endif

            #logice.info("Running stdout:\n{}".format(runresult['stdout']))
            logice.info("Running localtime: {} assesstime: {}\nstdout:\n{}".format(t1 - t0,
                       elapsed, stdout))
        else:
            logice.warn("no run cmd!")
        #endif

        return metric, runresult
    #end def

    @staticmethod
    def buildVariant(buildcmd, outputmode, call_fn):
        #TODO define this properly with compiler selection and different types of flags
        if buildcmd is not None and \
                outputmode != ICE_OUTPUT_MODE_STDOUT:
            logice.info("Building... {}".format(buildcmd))
            build_result = call_fn(buildcmd)
            if build_result['returncode']:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(build_result['stdout'],build_result['stderr']))
                raise RuntimeError("Problems on buildcmd! Ending search...")

            logice.info("Building stdout:\n{}".format(build_result['stdout']))
        #endif
    #end def

    @staticmethod
    def DEPgetMetricFromResult(runresult, tfunc):
        metric = None
        timingfunc = getTimingFunc(tfunc)
        if timingfunc:
            logice.debug("Using external function to get kernel timing: {}".format(timingfunc))
            try:
                metric = timingfunc(runresult['stdout'], runresult['stderr'])
            except Exception as e:
                logice.error("Error: {}. Problem parsing result by {}.\nStd\n {} \nErr:\n {}".format(e, tfunc,
                    runresult['stdout'],
                    runresult['stderr']))
                raise RuntimeError(e)
            #end try

            logice.debug("Output:\n {} \nErr:\n {}".format(runresult['stdout'], runresult['stderr']))
        else:
            metric = runresult['time']
        #endif
        return metric
    #endif

    @staticmethod
    def getMinMax(node_params):
        try:
            _min = node_params['min']
            _max = node_params['max']
        except KeyError as e:
            logice.error("The frontend should have put {} as optimization parameter.".format(e))
            raise
        except Exception as e:
            raise
        #endtry
        return (_min, _max)

    @staticmethod
    def getParamTup(node_params, paramspec):
        try:
            paramtup = ()
            # get the non-search params ordered in a tuple as
            # info to carry out transformations.
            for p in sorted(paramspec.iterkeys()):
                if p in node_params:
                    paramtup = paramtup + (node_params[p],)
        except KeyError as e:
            logice.error("The {} should be one of the parameter on the optimization.".format(e))
            raise
        except Exception as e:
            raise
        #endtry
        return paramtup

