'''

@author: thiago
'''

import logging
import argparse
import adddeps
#import opentuner
#from opentuner.measurement import MeasurementInterface

from searchtoolinterface import AbstractSearchTool

argparser = argparse.ArgumentParser(add_help=False)

log = logging.getLogger("OpenTunerTool")

#class OpenTunerTool(AbstractSearchTool, MeasurementInterface):
class OpenTunerTool(AbstractSearchTool):
    """ Opentuner driver to search optimization space """

    def __init__(self, optuni=None, ntests=10, suffixinfo='.ice.txt'): 
        AbstractSearchTool.__init__(self, "OpenTuner")
        log.debug("OpetunerTool init")
#        argparser_opentu = opentuner.default_argparser()
#        args = argparser_opentu.parse_args(['--no-dups','--test-limit',str(ntests),'--parallelism','1','--results-log-details','./log-details-'+suffixinfo])

#        MeasurementInterface.__init__(self, args)

        self.optuni = optuni 
#        self.convertOptSpace(self.__optuni)

    #TODO SearchTool should be abstract and have the convertOptSpace as method required.
    def convertOptUni(self, optuni):
#        print "OpenTunerTool convertOptSpace "
        print optuni

    def search(self):
        print "Opentunre main being called "
