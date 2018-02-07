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
from icelib.util.misc import getDynClass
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

    def convertOptUni(self, optuni):
        log.debug("start")
        self.__manipulator = ConfigurationManipulator()

        #
        # Going through the optimization space in optimization universe.
        #
        for space in optuni:
            ind_opt = 0
            for node in space:
                log.debug("node %s",node.val.name)

                # Loading the tool module (eg. RoseUiuc, Pips)
                try:
                    classname = str(node.val.name).split('.')[0]
                    optname = str(node.val.name).split('.')[1]
                    classmodule = \
                            getDynClass('icelib.tools.opts.'+classname.lower(),\
                            classname)
                except AttributeError, e:
                    attrs = [attr for attr in dir(classmodule) if not \
                            attr.startswith('_') ]
                    log.error("Attr Error %s. Attrs found are %s.",\
                            e, attrs)
                except Exception, e:
                    log.error("%s", e)

                # Loading the nested class that represents the optimization.
                try:
                    optname = str(node.val.name).split('.')[1]
                    classopt = getattr(classmodule, optname)
#                    transf = classopt()
                    #print classopt.getParams()
                except Exception, e:
                    log.error("%s", e)

                # Getting the parameters about the search and the optimization
                # to give to OpenTuner.
                paramspec = classopt.getParams()
                searchparamsspec = classopt.getSearchParams()

                # If the input specifies the type of the search parameters use
                # it here. Otherwise assume a default.
                if 'type' in node.val.params:
                    if node.val.params['type'].lower() == 'poweroftwo' and\
                            PowerOfTwo in searchparamsspec['type']:

                                (_min, _max, paramtup) = self.getMinMax(node.val.params,\
                                        paramspec)

                                self.__manipulator.add_parameter(PowerOfTwoParameter(('opttool',space.name,\
                                        ind_opt, node.val.name)+paramtup, _min, _max))

                    elif node.val.params['type'].lower() == 'integer' and\
                            Integer in searchparamsspec['type']:

                                (_min, _max, paramtup) = self.getMinMax(node.val.params,\
                                        paramspec)

                                self.__manipulator.add_parameter(IntegerParameter(('opttool',space.name,\
                                        ind_opt, node.val.name)+paramtup, _min, _max))

                    else:
                        log.error("Could not find the correct type for the\
                                param in opt {} in\
                                {}!".format(node.val.name, space.name))
                        #endif
                else:
                    # If there is no type on the optuni assume the 1st on in the
                    # list inside 'type' key on transformation param specs.
                    if Boolean == searchparamsspec['type'][0]:
                        try:
                            paramtup = ()
                            # get the non-search params ordered in a tuple as
                            # info to carry out transformations.
                            for p in sorted(paramspec.iterkeys()):
                                paramtup = paramtup + (node_params[p],)
                        except Exception, e:
                            log.error("{}".format(e))

                        self.__manipulator.add_parameter(BooleanParameter(('opttool',
                            space.name, ind_opt, node.val.name)+paramtup))

                    elif Integer == searchparamsspec['type'][0]:

                        (_min, _max, paramtup) = self.getMinMax(node.val.params,\
                                paramspec)

                        self.__manipulator.add_parameter(IntegerParameter(('opttool',space.name,\
                                ind_opt, node.val.name)+paramtup, _min, _max))

                    else:
                        log.error("Could not find the correct default type for the\
                                param in opt {} in\
                                {}!".format(node.val.name, space.name))

                        #endif

                ind_opt = ind_opt + 1
            #endfor node
        #endfor space

    def getMinMax(self, node_params, paramspec):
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

        try:
            paramtup = ()
            # get the non-search params ordered in a tuple as
            # info to carry out transformations.
            for p in sorted(paramspec.iterkeys()):
                paramtup = paramtup + (node_params[p],)
        except KeyError, e:
            log.error("The {} should be one of the parameter on the optimization.".format(e))
            sys.exit(1)
        except Exception, e:
            log.exception()
            sys.exit(1)
#            log.error("node_params: {} paramspec: {} - {} type {} args {}"\
#                    .format(node_params,paramspec,e, type(e).__name__, e.args))
        #endtry

        return (_min, _max, paramtup)

    def search(self):
        log.debug("init")
