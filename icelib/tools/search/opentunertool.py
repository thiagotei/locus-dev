'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys
import argparse
import adddeps
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner.search.manipulator import ConfigurationManipulator,\
BooleanParameter, PowerOfTwoParameter
from opentuner import IntegerParameter, PermutationParameter

from icelib.backend.codegen import CodeGen
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo, Boolean
from icelib.tools.toolinterface import AbstractTool
from icelib.tools.opts.opttoolinterface import AbstractOptTool
from icelib.util.misc import getDynClass, getOptClass, getToolClass,\
unwindBackup
from searchtoolinterface import AbstractSearchTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX

argparser = argparse.ArgumentParser(add_help=False)

log = logging.getLogger("OpenTunerTool")

class ToolSpec():
    """ It is an class to define information that is attached to the optimizations space.\
    It receives the opt space name, the tool and opt classes used and other info. """

    OPTTOOL = 0
    NOTOPTTOOL = 1

    def __init__(self, optspacename, toolclass, optclass, ind, extra, _type=OPTTOOL):
        self.optspacename = optspacename
        self.toolclass = toolclass
        self.optclass = optclass
        self.ind = ind
        self.type = _type
        self.extra = extra

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.iceargs = iceargs
        self.parsedsrcfiles = None
        self.optuni = None

        AbstractSearchTool.__init__(self, "OpenTuner")

        log.debug("OpetunerTool init")

        argparser_opentu = opentuner.default_argparser()
        self.otargs = argparser_opentu.parse_args(\
                ['--no-dups','--test-limit',str(self.iceargs.ntests),'--parallelism','1',\
                '--results-log-details','./log-details-'+self.iceargs.suffixinfo])

        MeasurementInterface.__init__(self, self.otargs)

        # Opentuner uses sqlalchemy that uses pickle.
        # Pickle cannot deserialize objects with nested class.
        # So, I cannot have ToolSpec insing OpenTunerTOol anymore.
        # In the same way the toolclass and optclass cannot be passed to
        # the ToolSpec. So I created a dict to not have to find them again
        # through getToolClass and getOptClass.
        self.toolclassdict = {}
        self.optclassdict = {}


    def convertOptUni(self, optuni):
        log.debug("start")
        self.optuni = optuni
        self.__manipulator = ConfigurationManipulator()

        #
        # Going through the optimization space in optimization universe.
        #
        for space in self.optuni:
            ind_opt = 0
            for opt in space.traverse():
                log.debug("opt %s",opt.val.name)

                # Loading the tool module (eg. RoseUiuc, Pips)
                try:
                    toolname = str(opt.val.name).split('.')[0]
                    toolclass = getToolClass('icelib.tools.opts.', toolname)

                    # Loading the nested class that represents the optimization.
                    optname = str(opt.val.name).split('.')[1]
                    optclass = getOptClass(toolclass, optname )
                except Exception, e:
                    log.error("%s", e)
                    sys.exit(1)
                finally:
                    self.toolclassdict[toolname] = toolclass
                    self.optclassdict[optname] = optclass

                # Getting the parameters about the search and the optimization
                # to give to OpenTuner.
                paramspec = optclass.getParams() # Types of fixed parameters
                searchparamsspec = optclass.getSearchParams() # Types of parameters required by the tool
                searchparamstype = optclass.getSearchTypes() # Types for the search

                paramtup = OpenTunerTool.getParamTup(opt.val.params, paramspec)

                # Going through the search params
                for p, v in opt.val.params.iteritems():
                    log.debug("sp {} = {} type {}".format(p,v,type(v)))
                    # Check if there is any search params
                    #TODO check if the attribute is a star, which means that the instruction 
                    # So far star is not used with opentuner
#                    if not searchparamsspec:
#                        self.__manipulator
#                    else:
                    if p in searchparamsspec:
                        if type(v) == PowerOfTwo:
                            self.__manipulator.add_parameter(\
                                PowerOfTwoParameter(\
                                    ToolSpec(space.name, toolname, optname, ind_opt, paramtup, ToolSpec.OPTTOOL),\
                                        v.min, v.max))
                        elif type(v) == Integer:
                            self.__manipulator.add_parameter(\
                                IntegerParameter(\
                                    ToolSpec(space.name, toolname, optname, ind_opt, paramtup, ToolSpec.OPTTOOL),\
                                        v.min, v.max))
                        elif type(v) == Boolean:
                            self.__manipulator.add_parameter(BooleanParameter(\
                                ToolSpec(space.name, toolname, optname, ind_opt, (v.info,)+paramtup, ToolSpec.OPTTOOL)))
                        elif type(v) == Enum:
                            self.__manipulator.add_parameter(EnumParameter(\
                                ToolSpec(space.name, toolname, optname, ind_opt, (v.info,)+paramtup, ToolSpec.OPTTOOL)), v.options)
                        else:
                            log.error("Could not find the correct type for the "
                                "param in opt {} in "
                                "{}!".format(opt.val.name, space.name))
                        #endif
                    #endif searchparamsspec
                    #endif
                #endfor

                ind_opt = ind_opt + 1
            #endfor opt
        #endfor space

        if self.optuni.search.buildoptionsparams and 'params' in self.optuni.search.buildoptionsparams:
            params_dict = self.optuni.search.buildoptionsparams['params']
            # Iterate over the params
            for key, val in params_dict.iteritems(): 
                self.__manipulator.add_parameter(IntegerParameter(key,val['min'],val['max']))

        # Check if there is anything to search!
        if not self.__manipulator.params:
            return False
        else:
            log.info("Search space size: {}".format(self.__manipulator.search_space_size()))
            return True


    @staticmethod
    def getMinMax(node_params):
        try:
            _min = node_params['min']
            _max = node_params['max']
        except KeyError, e:
            log.error("The frontend should have put {} as optimization parameter.".format(e))
            sys.exit(1)
        except Exception, e:
            log.exception()
            sys.exit(1)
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
        except KeyError, e:
            log.error("The {} should be one of the parameter on the optimization.".format(e))
            sys.exit(1)
        except Exception, e:
            log.exception()
            sys.exit(1)
        #endtry
        return paramtup

    def manipulator(self):
        return self.__manipulator

    def search(self):
        log.debug("init")

    @staticmethod
    def convertDesiredResult(cfg):
        # Convert cfg of this form
        # {('matmul', 'stripmine', 3): 8, ('matmul', 'interchange'): ['0', '4', '1', '5', '3', '2'], ('matmul', 'stripmine', 4): 8} 
        # that comes from a cfg to
        # {'matmul': [{'stripmine': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}], 'matmulRepeat': [{'unroll': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}]}
        #
        print cfg

#          sorted(cfg) 
        return cfg

    def search(self, parsedsrcfiles):
        from opentuner.tuningrunmain import TuningRunMain
        self.parsedsrcfiles = parsedsrcfiles
        oj = TuningRunMain(self, self.otargs)
        oh = oj.main()
        return oj

    def compile_and_run(self, desired_result, input, limit):
        log.info("start")

        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        #print "input ", input
        log.debug("cfg_id: {}\n{}".format(cfg_id, cfg))
        cfgmap = OpenTunerTool.convertDesiredResult(cfg)

        log.debug("cfgmap:\n{}".format(cfgmap))

        undoList = CodeGen.genCode(self.parsedsrcfiles, cfgmap, self.iceargs)

        #TODO define this properly with compiler selection and different types of flags
        if self.optuni.buildcmd and \
            self.iceargs.output <> ICE_OUTPUT_MODE_STDOUT:
            if self.optuni.search.buildoptionsparams and \
                'params' in self.optuni.buildoptionsparam:
                params_dict = self.optuni.buildoptionsparam['params']
                for key in params_dict:
                    # Check if the param is also part of the cfg.
                    if key in cfg:
                        paramsbuildcmd += " "+key+str(cfg[key])
                    #endif
                #end for
            #endif

            if self.optuni.compiler and self.optuni.buildoptionsparam:
                tmpbuildcmd = tmpbuildcmd.format(compiler=self.optuni.compiler,params="\""+paramsbuildcmd+"\"")
            elif self.optuni.compiler:
                tmpbuildcmd = tmpbuildcmd.format(compiler=self.optuni.compiler)
            elif self.optuni.search.buildoptionsparams:
                tmpbuildcmd = tmpbuildcmd.format(params=paramsbuildcmd)

            log.debug("buildcmd: {}".format(tmpbuildcmd))
            build_result = self.call_program(tmpbuildcmd)
            assert build_result['returncode'] == 0
        #endif

        if self.optuni.runcmd and self.iceargs.output <> ICE_OUTPUT_MODE_STDOUT:
            runresult = self.call_program(self.optuni.runcmd)
            assert runresult['returncode'] == 0
        else:
            log.warn("no run cmd!")

        # Undo the if changes are in place for next tests.
        if self.iceargs.output == ICE_OUTPUT_MODE_INPLACE:
            log.debug("undolist after each run: {}".format(undoList))
            for ud in undoList:
                unwindBackup(ud[1], ud[0])

        #TODO add external function parse metric

        log.info("end")
