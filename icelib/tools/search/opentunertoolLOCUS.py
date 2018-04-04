'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys
import argparse, copy
#import adddeps
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner.search.manipulator import ConfigurationManipulator,\
BooleanParameter, PowerOfTwoParameter, EnumParameter
from opentuner import IntegerParameter, PermutationParameter
from opentuner import Result

from icelib.backend.codegen import CodeGen
#from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo, Boolean, Enum
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, RangeExpr
from icelib.tools.toolinterface import AbstractTool
from icelib.tools.opts.opttoolinterface import AbstractOptTool
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor
from icelib.util.misc import getDynClass, getOptClass, getToolClass,\
unwindBackup, getTimingFunc
from searchtoolinterface import AbstractSearchTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX

argparser = argparse.ArgumentParser(add_help=False)

logice = logging.getLogger("OpenTunerToolLocus")

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.iceargs = iceargs
        self.parsedsrcfiles = None
        self.optuni = None

        AbstractSearchTool.__init__(self, "OpenTuner")

        logice.debug("init")

        argparser_opentu = opentuner.default_argparser()
        self.otargs = argparser_opentu.parse_args(
                ['--no-dups','--test-limit',str(self.iceargs.ntests),'--parallelism','1'])
#                '--results-log-details','./opentuner-log-details-'+self.iceargs.suffixinfo])

        MeasurementInterface.__init__(self, self.otargs)

        # OpenTuner was returning weird error messages when passing the 
        # ToolSpec object. So I pass the a string in place save the ToolSpec 
        # obj in this dict.
        self.otparamdict = {}

    def convertOptUni(self, optuni):
        logice.debug("start")
        self.optuni = optuni

        searchnodes = []
        for name, ent in optuni.iteritems():
            logice.debug("name: %s",name)
            for ty in OrBlock, OptionalStmt,\
                    OrStmt, SearchEnum,\
                    SearchPowerOfTwo:

                visitor = GenericVisitor(ty)
                visitor.visit(ent)
                searchnodes.extend(visitor.values)
                #searchnodesid.extend([x.id for _,x in visitor.values])
            #endfor ty
        #endfor optuni

        info = "\n".join([str(n.id)+" "+repr(n) for _,n in searchnodes])
        logice.debug("end. Searchable nodes:\n%s", info)

        self.__manipulator = ConfigurationManipulator()

        for _,node in searchnodes:
            if type(node) is OrBlock:
                self.__manipulator.add_parameter(EnumParameter(str(node.id),
                    range(len(node.blocks))))
            elif type(node) is OptionalStmt:
                self.__manipulator.add_parameter(BooleanParameter(str(node.id)))
            elif type(node) is OrStmt:
                self.__manipulator.add_parameter(EnumParameter(str(node.id),
                    range(len(node.stmts))))
            elif type(node) is SearchEnum:
                self.__manipulator.add_parameter(EnumParameter(str(node.id),
                    range(len(node.values))))
            elif type(node) is SearchPowerOfTwo:
                self.__manipulator.add_parameter(PowerOfTwoParameter(str(node.id),
                    node.rangeexpr.min.value,node.rangeexpr.max.value))
            elif type(node) is SearchInteger:
                self.__manipulator.add_parameter(IntegerParameter(str(node.id),
                    node.rangeexpr.min.value, node.rangeexpr.max.value))
            else:
                logice.error("Could not find the correct type for the node {}"
                    "!".format(node))

#        if self.optuni.search.buildoptions and 'params' in self.optuni.search.buildoptions:
#            params_dict = self.optuni.search.buildoptions['params']
            # Iterate over the params
#            for key, val in params_dict.iteritems(): 
#                self.__manipulator.add_parameter(IntegerParameter(key,val['min'],val['max']))

        # Check if there is anything to search!
        if not self.__manipulator.params:
            return False
        else:
            logice.info("Search space size: {}".format(self.__manipulator.search_space_size()))
            return True

    def manipulator(self):
        return self.__manipulator

    def convertDesiredResult(self, cfg):
        cfgoptuni = copy.deepcopy(self.optuni)

        return cfgoptuni

    def search(self, parsedsrcfiles):
        from opentuner.tuningrunmain import TuningRunMain
        self.parsedsrcfiles = parsedsrcfiles

        if self.optuni.search.prebuildcmd and self.iceargs.output <> ICE_OUTPUT_MODE_STDOUT:
            prebuildres = self.call_program(self.optuni.search.prebuildcmd)
            assert prebuildres['returncode'] == 0

        oj = TuningRunMain(self, self.otargs)
        oh = oj.main()
        return oj

    def save_final_config(self, configuration):
        logice.info("Final config: {}".format(configuration.data))

    def compile_and_run(self, desired_result, input, limit):
        logice.info("compile_and_run start")

        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        #print "input ", input
        logice.info("cfg_id: {}\n{}".format(cfg_id, cfg))
        try:
            cfgoptuni = self.convertDesiredResult(cfg)

            logice.debug("cfgoptuni:\n{}".format(cfgoptuni))

            undoList = CodeGen.genCode(self.parsedsrcfiles, cfgoptuni,\
                self.iceargs, cfg_id)
        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        #TODO define this properly with compiler selection and different types of flags
        tmpbuildcmd = self.optuni.search.buildcmd

        if self.optuni.search.buildcmd and \
            self.iceargs.output != ICE_OUTPUT_MODE_STDOUT:

# TODO  Needs to find the compiler first. Either allow one single compiler, or do one search for each compiler, or 
# make opentuner select a compiler.
#            if self.optuni.search.buildoptions and \
#                'params' in self.optuni.search.buildoptions:
#
 #               params_dict = self.optuni.search.buildoptions['params']
 #               for key in params_dict:
 #                   # Check if the param is also part of the cfg.
 #                   if key in cfg:
 #                       paramsbuildcmd += " "+key+str(cfg[key])
                    #endif
                #end for
            #endif

#            if self.optuni.search.compiler and self.optuni.search.buildoptions:
#                tmpbuildcmd = tmpbuildcmd.format(compiler=self.optuni.search.compiler,params="\""+paramsbuildcmd+"\"")
#            elif self.optuni.search.compiler:
#                tmpbuildcmd = tmpbuildcmd.format(compiler=self.optuni.search.compiler)
#            elif self.optuni.search.buildoptions:
#                tmpbuildcmd = tmpbuildcmd.format(params=paramsbuildcmd)

            logice.debug("buildcmd: {}".format(tmpbuildcmd))
            build_result = self.call_program(tmpbuildcmd)
            if build_result['returncode']:
                logice.debug("stdout: {}\nstderr: "
                        "{}".format(build_result['stdout'],build_result['stderr']))
            assert build_result['returncode'] == 0
        #endif

        if self.optuni.search.runcmd and self.iceargs.output <> ICE_OUTPUT_MODE_STDOUT:
            runresult = self.call_program(self.optuni.search.runcmd)
            if runresult['returncode']:
                logice.debug("stdout: {}\nstderr: "
                        "{}".format(runresult['stdout'],runresult['stderr']))
            assert runresult['returncode'] == 0
        else:
            logice.warn("no run cmd!")

        # Undo the if changes are in place for next tests.
        if self.iceargs.output == ICE_OUTPUT_MODE_INPLACE:
            logice.debug("undolist after each run: {}".format(undoList))
            for ud in undoList:
                unwindBackup(ud[1], ud[0])

        # External function parse metric
        timingfunc = getTimingFunc(self.iceargs.tfunc)
        if timingfunc:
            metric = timingfunc(runresult['stdout'], runresult['stderr'])
            logice.debug("Using external function to get kernel timing: {}".format(timingfunc))
            logice.debug("Output:\n {} \nErr:\n {}".format(runresult['stdout'], runresult['stderr']))
        else:
            metric = run_result['time']

        logice.info("Run cfg_id: {} time: {} cc: {} cfg: {}".format(cfg_id, metric, "X", cfg))
        return Result(time=metric)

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

