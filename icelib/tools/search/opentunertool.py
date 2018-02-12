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

from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo, Boolean
from icelib.tools.toolinterface import AbstractTool
from icelib.tools.opts.opttoolinterface import AbstractOptTool
from icelib.util.misc import getDynClass, getOptClass, getToolClass
from searchtoolinterface import AbstractSearchTool

argparser = argparse.ArgumentParser(add_help=False)

log = logging.getLogger("OpenTunerTool")

class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, optuni=None, ntests=10, suffixinfo='.ice.txt'): 
        AbstractSearchTool.__init__(self, "OpenTuner")

        log.debug("OpetunerTool init")

        argparser_opentu = opentuner.default_argparser()
        args = argparser_opentu.parse_args(['--no-dups','--test-limit',str(ntests),'--parallelism','1','--results-log-details','./log-details-'+suffixinfo])

        MeasurementInterface.__init__(self, args)

        self.optuni = optuni 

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

    def convertOptUni(self, optuni):
        log.debug("start")
        self.__manipulator = ConfigurationManipulator()

        #
        # Going through the optimization space in optimization universe.
        #
        for space in optuni:
            ind_opt = 0
            for opt in space.traverse():
                log.debug("opt %s",opt.val.name)

                # Loading the tool module (eg. RoseUiuc, Pips)
                try:
                    classname = str(opt.val.name).split('.')[0]
                    toolclass = getToolClass('icelib.tools.opts.', classname)

                    # Loading the nested class that represents the optimization.
                    optclass = getOptClass(toolclass, str(opt.val.name).split('.')[1])
                except Exception, e:
                    log.error("%s", e)

                # Getting the parameters about the search and the optimization
                # to give to OpenTuner.
                paramspec = optclass.getParams() # Types of fixed parameters
                searchparamsspec = optclass.getSearchParams() # Types of parameters required by the tool
                searchparamstype = optclass.getSearchTypes() # Types for the search

                paramtup = OpenTunerTool.getParamTup(opt.val.params, paramspec)

                # If the input specifies the type of the search parameters use
                # it here. Otherwise assume a default.
                if 'type' in opt.val.params:

                    if opt.val.params['type'].lower() == 'poweroftwo' and PowerOfTwo in searchparamstype:

                        (_min, _max) = self.getMinMax(opt.val.params[searchparamsspec.keys()[0]])

                        self.__manipulator.add_parameter(PowerOfTwoParameter(self.ToolSpec(space.name, toolclass, optclass, ind_opt, paramtup, self.ToolSpec.OPTTOOL), _min, _max))

                    elif opt.val.params['type'].lower() == 'integer' and\
                            Integer in searchparamstype:

                        (_min, _max) = self.getMinMax(opt.val.params[searchparamsspec.keys()[0]])

                        self.__manipulator.add_parameter(IntegerParameter(self.ToolSpec(space.name, toolclass, optclass, ind_opt, paramtup, self.ToolSpec.OPTTOOL), _min, _max))

                    else:
                        log.error("Could not find the correct type for the "
                                "param in opt {} in "
                                "{}!".format(opt.val.name, space.name))
                    #endif
                else:
                    # If there is no type on the optuni assume the 1st on in the
                    # list inside 'type' key on transformation param specs.
                    if Boolean == searchparamstype[0]:
                        # Why I wrote this ???? And if value of the key is not a subtype of a Paramater keep going to the next level recursively.

                        self.__manipulator.add_parameter(BooleanParameter(\
                            self.ToolSpec(space.name, toolclass, optclass, ind_opt, paramtup, self.ToolSpec.OPTTOOL)))

                    elif Integer == searchparamstype[0]:

                        (_min, _max) = self.getMinMax(opt.val.params[searchparamsspec.keys()[0]])

                        self.__manipulator.add_parameter(IntegerParameter(\
                            self.ToolSpec(space.name, toolclass, optclass, ind_opt, paramtup, self.ToolSpec.OPTTOOL), _min, _max))

                    elif PowerOfTwo == searchparamstype[0]:

                        (_min, _max) = self.getMinMax(opt.val.params[searchparamsspec.keys()[0]])

                        self.__manipulator.add_parameter(PowerOfTwoParameter(\
                            self.ToolSpec(space.name, toolclass, optclass, ind_opt, paramtup, self.ToolSpec.OPTTOOL), _min, _max))

                    else:
                        log.error("Could not find the correct default type for the "
                                "param in opt {} in "
                                "{}!".format(opt.val.name, space.name))

                    #endif

                ind_opt = ind_opt + 1
            #endfor opt
        #endfor space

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

    def search(self):
        log.debug("init")

    @staticmethod
    def convertDesiredResult(cfg):
        # Convert cfg of this form
        # {('matmul', 'stripmine', 3): 8, ('matmul', 'interchange'): ['0', '4', '1', '5', '3', '2'], ('matmul', 'stripmine', 4): 8} 
        # that comes from a cfg to
        # {'matmul': [{'stripmine': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}], 'matmulRepeat': [{'unroll': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}]}
        #
        
#          sorted(cfg) 
        return cfg

    def compile_and_run(self, desired_result, input, limit):
        log.info("start")

        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        #print "input ", input
        log.debug("cfg_id: {}\n{}".format(cfg_id, cfg))
        cfg_map = OpenTunerTool.convertDesiredResult(cfg)

        log.debug("cfg_map:\n{}".format(cfg_map))

        undoList = []

        log.info("end")
