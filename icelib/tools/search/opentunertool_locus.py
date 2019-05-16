'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy, time, math
#import adddeps
import opentuner
from types import NoneType
from datetime import datetime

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
from searchtoolinterface import AbstractSearchTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX
from icelib.util.exceptions import OptimizationError
from icelib.backend.interpreter import topblkinterpreter
from icelib.tools.search.handlers.defaulthandlers import PrebuildHandler,\
        BuildHandler, EvalHandler, CheckHandler, ResultHandler

import icelib.tools.search.searchbase as searchbase
import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)
argparser.add_argument('--otprune',
                        required=False, default=False, action='store_true',
                        help="OpenTuner: Prune the configuration of the OR blocks before checking bounds.")


logice = logging.getLogger(__name__)

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, 
            iceargs,
            prebuildhandler=PrebuildHandler,
            buildhandler=BuildHandler,
            evalhandler=EvalHandler,
            checkhandler=CheckHandler,
            resulthandler=ResultHandler):
        self.iceargs = iceargs
        self.parsedsrcfiles = None
        self.optuni = None
        self.prebuildhandler = prebuildhandler
        self.buildhandler = buildhandler
        self.evalhandler = evalhandler
        self.checkhandler = checkhandler
        self.resulthandler = resulthandler

        AbstractSearchTool.__init__(self, "OpenTuner")

        self.timing = {searchbase.TIME_GEN:[], 
                        searchbase.TIME_CHK:[], 
                        searchbase.TIME_RUN:[], 
                        searchbase.TIME_BLD:[], 
                        searchbase.TIME_SRCH:[]}

        otlistargs = ['--no-dups','--test-limit',str(self.iceargs.ntests),'--parallelism','1']
#                '--results-log-details','./opentuner-log-details-'+self.iceargs.suffixinfo])

        logice.info("Max number of tests: {}".format(self.iceargs.ntests))
        if self.iceargs.stop_after:
            logice.info("Stop search after {} minutes.".format(self.iceargs.stop_after))
            otlistargs.append('--stop-after')
            otlistargs.append(str(self.iceargs.stop_after * 60))
        else:
            logice.info("No time limit for the search.".format())
        #endif

        argparser_opentu = opentuner.default_argparser()
        self.otargs = argparser_opentu.parse_args(otlistargs)

        MeasurementInterface.__init__(self, self.otargs)

        # Roof limit: number of times of the fastest experiment so far0
        self.timeoutfactor = self.iceargs.timeoutfactor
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
            dictid = {n.unqid:(p,n,s) for p,n,s in visitor.values}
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
            paramkey = str(node.unqid)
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

    def search(self, origmetric=None):
        self.searchstarttime = datetime.now()
        srch_start = time.time()

        from opentuner.tuningrunmain import TuningRunMain

        self.origmetric = origmetric
        logice.info("Orig metric {}.".format(self.origmetric))

        # prebuild handler
        searchobj = self.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        if prebuildcmd is not None and\
            self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            self.prebuildhandler.run(prebuildcmd)
        #endif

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
            if self.iceargs.debug and \
                    han.level <= logging.DEBUG:
                han.setLevel(logging.DEBUG)

        #han.getLevel() <= logging.DEBUG:

        if self.iceargs.debug:
            logice.setLevel(logging.DEBUG)
        #print "logice level", logice.getEffectiveLevel()

        # Go for search!
        with self.resulthandler() as rh:
            self.reshanobj = rh
            oh = self._trm.main()

        srch_end = time.time()
        self.timing[searchbase.TIME_SRCH].append(srch_end - srch_start)

        searchbase.printTimingReport(self.timing)

        return self._trm
    #enddef

    def save_final_config(self, configuration):
        best_result = self._trm.search_driver.best_result
        metric = best_result.time
        cfg    = configuration.data
        cfgotid = best_result.configuration_id
        cfgint = {int(key):val for key, val in cfg.iteritems()}

        logice.info("Final Best Result id: {} otid: {} metric: {} origmetric: {} "
                "speedup: {} cfgexec: {} cfgsinvalid: {} config: "
                "{}".format(
                    self.idsmap[cfgotid], cfgotid, metric,
                    None if self.origmetric is None else self.origmetric,
                    None if self.origmetric is None else self.origmetric/metric,
                    self.cfgsexecuted, self.cfgsinvalid,
                    searchbase.prettyprintcfg(self.searchnodes, cfgint)))

        logice.info(cfgint)

        # Converts the final best result into self.optuni to be used later.
        # For instance, on saving the best_<something>.locus file.
        searchbase.convertDesiredResult(self.searchnodes, cfgint, self.revertsearch)
        self.finalresult = self.optuni
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        logice.info("start (search time {} (sec))".format(
            (datetime.now() - self.searchstarttime).total_seconds()))

        cfg = desired_result.configuration.data
        self.cfgid += 1
        cfg_idot = desired_result.configuration_id
        self.idsmap[cfg_idot] = self.cfgid

        # change back the key of the cfg to integer
        cfgint = {int(key):val for key, val in cfg.iteritems()}

        searchobj = self.optuni.search

        try:
            logice.info("cfgint:\n{}".format(cfgint))

            #for ent in self.optuni.entities():
            #    ent.show()
            #sys.stdout.flush()

            if self.iceargs.otprune:
                # Convert the ORs only, get a new searchnodes to be used at checkbounds.
                orlist = searchbase.convertOnlyORDesiredResult(self.searchnodes, cfgint, self.revertsearch)

                logice.info("~~~ cfg_id: {} OR nodes -> {}".format(self.cfgid, orlist))

                searchnodes_aux = {}

                # Global scope added to the search space.
                OpenTunerTool._buildSearchNodes(self.optuni.topblk, searchnodes_aux)

                # Add each CodeReg to the search space.
                for name, ent in self.optuni.iteritems():
                    logice.debug("name: %s",name)
                    OpenTunerTool._buildSearchNodes(ent, searchnodes_aux)
                    #ent.show()
                #endfor optuni
            else:
                searchnodes_aux = self.searchnodes
            #endif

            logice.info("@@@ cfg_id: {} ot_id: {} -> {}".format(self.cfgid, cfg_idot,
                searchbase.prettyprintcfg(searchnodes_aux, cfgint)))
                #searchbase.prettyprintcfg(self.searchnodes, cfgint)))

            try:
                # Check searchable variable found is between the range.
                # It is important if searchable variables depends on another
                # searchable variables the values will only be known at this time,
                # at "runtime".
                #optimizer.checkBounds(self.searchnodes, cfgint)
                optimizer.checkBounds(searchnodes_aux, cfgint)
            except Exception as e:
                # Code generation failed, go to next!
                self.cfgsinvalid += 1
                #logice.exception(e)
                logice.warn(e)
                # Fixed What to return to OpenTuner when experiment fail?
                return Result(state='ERROR',time=float('inf'))
            #end except

            searchbase.convertDesiredResult(searchnodes_aux, cfgint, self.revertsearch)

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
            self.timing[searchbase.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            return Result(state='ERROR',time=float('inf'))

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        finally:
            searchbase.revert2origsearchnodes(self.searchnodes, self.revertsearch)
            logice.debug("Returned the optuni to original state.")
        #end try
    
        if self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            metric, self.metricmin, self.elapsedmin, evalstat = searchbase.empiricalEvaluation(self.timing,
                                       self.buildhandler, localbuildcmd,
                                       self.evalhandler, localruncmd,
                                       self.checkhandler, localcheckcmd,
                                       self.reshanobj, self.iceargs.timeout,
                                       self.elapsedmin, self.iceargs.upper_limit,  
                                       self.timeoutfactor, self.metricmin, self.origmetric,
                                       self.iceargs.tfunc, self.cfgid, self.cfgsexecuted,
                                       cfgint, self.searchnodes, self.optuni)
        #endif

        # Number of configurations executed
        self.cfgsexecuted += 1

        searchbase.variantEpilog(undoList, self.iceargs.output)

        if evalstat == searchbase.EVAL_TIMEOUT:
            resobj = Result(time=float('inf'), state='TIMEOUT')
        else:
            resobj = Result(time=metric)
        #endif

        return resobj
   #enddef 
