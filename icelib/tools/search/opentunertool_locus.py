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

        self.timing = {OpenTunerTool.TIME_GEN:[], 
                        OpenTunerTool.TIME_CHK:[], 
                        OpenTunerTool.TIME_RUN:[], 
                        OpenTunerTool.TIME_BLD:[], 
                        OpenTunerTool.TIME_SRCH:[]}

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

        optobj.origmetric = origmetric
        logice.info("Orig metric {}.".format(optobj.origmetric))

        #ret = self.search_construct(self, self, origmetric)

        # prebuild handler
        searchobj = optobj.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        if prebuildcmd is not None and\
            optobj.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            self.prebuildhandler.run(prebuildcmd)
        #endif

        srch_end = time.time()
        self.timing[OpenTunerTool.TIME_SRCH].append(srch_end - srch_start)

        searchbase.printTimingReport(self.timing)

        return ret
    #enddef

