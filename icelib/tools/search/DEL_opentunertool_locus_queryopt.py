'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy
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

import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)

#logice = logging.getLogger("OpenTunerToolLocus")
logice = logging.getLogger(__name__)

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.iceargs = iceargs
        self.parsedsrcfiles = None
        self.optuni = None

        AbstractSearchTool.__init__(self, "OpenTuner")

        logice.info("Number of tests: %d",self.iceargs.ntests)

        argparser_opentu = opentuner.default_argparser()
        self.otargs = argparser_opentu.parse_args(
                ['--no-dups','--test-limit',str(self.iceargs.ntests),'--parallelism','1'])
#                '--results-log-details','./opentuner-log-details-'+self.iceargs.suffixinfo])

        MeasurementInterface.__init__(self, self.otargs)

        self.finalresult = None
        self.cfgsexecuted = 0

        # OpenTuner was returning weird error messages when passing the 
        # ToolSpec object. So I pass the a string in place save the ToolSpec 
        # obj in this dict.
        self.otparamdict = {}

    @staticmethod
    def queryOpt(optuni, parsedsrcfiles, iceargs):
        ## Get all the query information before going to define the space.
        ## this has not been implemented to be use with multiple code regios using the same label.
        ## FIXME: this needs to be generalized to check for variables on the scope and other query functions.
        for spacename, ent in optuni.iteritems():
            visitor = GenericVisitorWScope(FuncCall)
            visitor.visit(ent)
            for p,n,s in visitor.values:
                #print "FuncCall \\",n.name,"\\", type(n.name)
                if n.name == ID("Query.LoopNestInfo"):
                    #print "+++Found !!!", n, " in ", spacename
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.LoopNestInfo()
                                ret = optobj.apply(v_psf, None, spacename, None, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(int, ret.value))
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                #print "ret from LoopNestInfo", ret
                elif n.name == ID("Query.IsPerfectLoopNest"):
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.IsPerfectLoopNest()
                                ret = optobj.apply(v_psf, None, spacename, None, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(bool, ret.value))
                elif n.name == ID("Query.IsDepAvailable"):
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.IsDepAvailable()
                                ret = optobj.apply(v_psf, None, spacename, iceargs, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(bool, ret.value))

                #else:
                #    print "---Not Found"

        ## what if the search variable is inside an if or for and it 
        ## never gets executed because it depends in variable of the code? It should not be in the search.
        ## A simple dead code elimination does the job here.
        for ent in optuni.entities():
            logice.info("DeadCodeElimination Starting on {} ...".format(ent.id.name))
            #ent.show()
            dead = optimizer.DeadCodeElimination(ent)
            dead.execute()
            #ent.show()
            logice.info("DeadCodeElimination Ended on {} ...".format(ent.id.name))
        #endif
    #endif

    def convertOptUni(self, inpoptuni, parsedsrcfiles):
        logice.debug("start")
        self.optuni = copy.deepcopy(inpoptuni)
        self.parsedsrcfiles = parsedsrcfiles

        self.queryOpt(self.optuni, self.parsedsrcfiles, self.iceargs)

        self.revertsearch = {}
        self.searchnodes = {}
        for name, ent in self.optuni.iteritems():
            logice.debug("name: %s",name)
            for ty in OrBlock, OptionalStmt,\
                    OrStmt, SearchEnum,\
                    SearchPerm, \
                    SearchPowerOfTwo:

                visitor = GenericVisitorWScope(ty)
                visitor.visit(ent)
                dictid = {n.id:(p,n,s) for p,n,s in visitor.values}
                self.searchnodes.update(dictid)
                #searchnodesid.extend([x.id for _,x in visitor.values])
            #endfor ty
        #endfor optuni

        #info = "\n".join([str(val[1].id)+" "+repr(val[1]) for key,val in
         #   self.searchnodes.iteritems()])
        logice.info("end. Searchable nodes:\n%s", self._prettyprintcfg())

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
                    logice.warning("SearchPowerOfTwo {} min: {} max: {} set to {}".format(paramkey, _min.value, _max.value, t.value))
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
                    logice.warning("SearchInteger {} min: {} max: {} set to {}".format(paramkey, _min.value, _max.value, t.value))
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

    def convertDesiredResult(self, cfgint):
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

    def _prettyprintcfg(self, cfg=None, sep=", "):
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

    def _revert2origsearchnodes(self):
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

    #def search(self, parsedsrcfiles):
    def search(self, origmetric=None):
        from opentuner.tuningrunmain import TuningRunMain
        #self.parsedsrcfiles = parsedsrcfiles
        self.origmetric = origmetric
        logice.info("Orig metric {}.".format(self.origmetric))

        if self.optuni.search.prebuildcmd is not None and\
            self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            prebuildres = self.call_program(self.optuni.search.prebuildcmd)
            assert prebuildres['returncode'] == 0

        # Opentuner adds their own handlers, which is not nice.
        # So, I save and add my handlers back.
        myhandlers = logging.getLogger().handlers
        savedhandlers = []
        for han in myhandlers:
            savedhandlers.append(han)

        self._trm = TuningRunMain(self, self.otargs)

        otunerhandlers = logging.getLogger().handlers
        for han in otunerhandlers:
            han.setLevel(logging.CRITICAL)

        #root = logging.getLogger()
        #root.setLevel(logging.DEBUG)

        for han in savedhandlers:
            logging.getLogger().addHandler(han)
            if self.iceargs.debug:
                han.setLevel(logging.DEBUG)

        if self.iceargs.debug:
            logice.setLevel(logging.DEBUG)
        #print "logice level", logice.getEffectiveLevel()

        # Go for search!
        oh = self._trm.main()

        return self._trm
    #enddef

    def save_final_config(self, configuration):
        best_result = self._trm.search_driver.best_result
        metric = best_result.time
        cfg    = configuration.data

        logice.info("Final Best Result id: {} metric: {} origmetric: {} speedup: {} cfgexec: {} config: "
                "{}".format(
                    best_result.configuration_id, metric,
                    None if self.origmetric is None else self.origmetric,
                    None if self.origmetric is None else self.origmetric/metric,
                    self.cfgsexecuted,
                    self._prettyprintcfg(cfg)))

        cfgint = {int(key):val for key, val in cfg.iteritems()}
        logice.info(cfgint)

        # Converts the final best result into self.optuni to be used later.
        # For instance, on saving the best_<something>.locus file.
        self.convertDesiredResult(cfgint)
        self.finalresult = self.optuni
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        logice.debug("start")

        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        # change back the key of the cfg to integer
        cfgint = {int(key):val for key, val in cfg.iteritems()}

        #print "input ", input
        logice.info("@@@ cfg_id: {} -> {}".format(cfg_id, self._prettyprintcfg(cfg)))
        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(self.searchnodes, cfgint)
        except Exception as e:
            # Code generation failed, go to next!
            #logice.exception(e)
            logice.warning(e)
            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            #self.convertdebug.write("### Cfg {}.\n".format(cfg_id))

            self.convertDesiredResult(cfgint)

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))

            undoList = CodeGen.genCode(self.parsedsrcfiles, self.orighashes, self.optuni,\
                self.iceargs, cfg_id)

        except OptimizationError as e:
            return Result(state='ERROR',time=float('inf'))

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        finally:
            self._revert2origsearchnodes()
            logice.debug("Returned the optuni to original state.")
        #end try

        searchobj = self.optuni.search
        tmpbuildcmd = searchobj.buildcmd

        #TODO define this properly with compiler selection and different types of flags
        if searchobj.buildcmd is not None and \
            self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:

# TODO  Needs to find the compiler first. Either allow one single compiler, or do one search for each compiler, or 
# make opentuner select a compiler.
#            if searchobj.buildoptions and \
#                'params' in searchobj.buildoptions:
#
 #               params_dict = searchobj.buildoptions['params']
 #               for key in params_dict:
 #                   # Check if the param is also part of the cfg.
 #                   if key in cfg:
 #                       paramsbuildcmd += " "+key+str(cfg[key])
                    #endif
                #end for
            #endif

#            if searchobj.compiler and searchobj.buildoptions:
#                tmpbuildcmd = tmpbuildcmd.format(compiler=searchobj.compiler,params="\""+paramsbuildcmd+"\"")
#            elif searchobj.compiler:
#                tmpbuildcmd = tmpbuildcmd.format(compiler=searchobj.compiler)
#            elif searchobj.buildoptions:
#                tmpbuildcmd = tmpbuildcmd.format(params=paramsbuildcmd)

            logice.info("Building... {}".format(tmpbuildcmd))
            build_result = self.call_program(tmpbuildcmd)
            if build_result['returncode']:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(build_result['stdout'],build_result['stderr']))
                raise RuntimeError("Problems on buildcmd! Ending search...")
        #endif

        metric = 0
        if searchobj.runcmd is not None and self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            ompth = os.getenv('OMP_NUM_THREADS', None)
            logice.info("Running... {} | Omp threads {}".format(searchobj.runcmd, ompth))
            runresult = self.call_program(searchobj.runcmd)
            if runresult['returncode']:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(runresult['stdout'],runresult['stderr']))
                raise RuntimeError("Problems on runcmd! Ending search...")

            # External function parse metric
            metric = OpenTunerTool.getMetricFromResult(runresult, self.iceargs.tfunc)

        else:
            logice.warning("no run cmd!")
        #endif

        ckretcode = None
        if searchobj.checkcmd is not None:
            runck = self.call_program(searchobj.checkcmd)
            maxl = 15
            ckstdout = runck['stdout']
            ckstderr = runck['stderr']
            ckretcode = runck['returncode']
            logice.info("Checking retcode: {} {} stderr: {} stdout: {}".format(
                ckretcode, searchobj.checkcmd,
                ckstdout[:maxl] + ".." if len(ckstdout) > maxl else ckstdout,
                ckstderr[:maxl] + ".." if len(ckstderr) > maxl else ckstderr))
        #endif

        # Undo the if changes are in place for next tests.
        if self.iceargs.output == ICE_OUTPUT_MODE_INPLACE:
            logice.debug("undolist after each run: {}".format(undoList))
            for ud in undoList:
                unwindBackup(ud[1], ud[0])

        # Number of configurations executed
        self.cfgsexecuted += 1

        logice.info("Run cfg_id: {} cfgexec: {} check: {} time: {} speedup: {} cc: {} cfg: {} ".format(cfg_id,
            self.cfgsexecuted, ckretcode,
            metric, None if self.origmetric is None else self.origmetric/metric,
            "X", self._prettyprintcfg(cfg)))

        return Result(time=metric)
    #end def

    @staticmethod
    def getMetricFromResult(runresult, tfunc):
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

