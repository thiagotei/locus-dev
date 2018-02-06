'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
import argparse
import adddeps
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner.search.manipulator import ConfigurationManipulator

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
        log.debug("[convertOptSpace] start")
        self.__manipulator = ConfigurationManipulator()

        #
        # Going through the optimization space in optimization universe.
        #
        for space in optuni:
            for node in space:
                log.debug("node %s",node.val.name)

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

                try:
                    optname = str(node.val.name).split('.')[1]
                    classopt = getattr(classmodule, optname)
#                    transf = classopt()
                    #print classopt.getParams()
                except AttributeError, e:
                    log.error("Attr Error %s.", e, attrs)
                except Exception, e:
                    log.error("%s", e)


    def search(self):
        log.debug("[search] init")
