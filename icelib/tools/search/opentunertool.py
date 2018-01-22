'''

@author: thiago
'''

import adddeps
import opentuner
from opentuner.measurement import MeasurementInterface

from searchtool import SearchTool

class OpenTunerTool(SearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, optuni, ntests=10, suffixinfo='.ice.txt'): 
        print "OpetunerTool being called"
#        argparser_opentu = opentuner.default_argparser()
#        args = argparser_opentu.parse_args(['--no-dups','--test-limit',str(ntests),'--parallelism','1','--results-log-details','./log-details-'+suffixinfo])

        MeasurementInterface.__init__(self, args)
        SearchTool.__init__(self, "OpenTuner")

        self.__optuni = optuni 
        self.convertOptSpace(self.__optuni)

    #TODO SearchTool should be abstract and have the convertOptSpace as method required.
    def convertOptSpace(self, optuni):
        print "OpenTunerTool convertOptSpace "
        print optuni

    def main(self):
        print "Opentunre main being called "
