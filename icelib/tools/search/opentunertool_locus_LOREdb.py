'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os, copy
import argparse
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner import Result

from searchtoolinterface import AbstractSearchTool
from icelib.tools.search.opentunertool_locus import OpenTunerTool
from icelib.tools.search.opentunertool_locus_queryopt import OpenTunerTool as OpTuToolQry
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT

argparser = argparse.ArgumentParser(add_help=False)
logice = logging.getLogger(__name__)

class OpenTunerToolLoredb(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.optool = OpenTunerTool(iceargs)
        self.finalresult = self.optool.finalresult
        AbstractSearchTool.__init__(self, "OpenTunerLoreDb")

        logice.info("Number of tests: %d",self.optool.iceargs.ntests)

        MeasurementInterface.__init__(self, self.optool.otargs)

    def convertOptUni(self, inpoptuni, parsedsrcfiles):
        optuni = copy.deepcopy(inpoptuni)
        OpTuToolQry.queryOpt(optuni, parsedsrcfiles, self.optool.iceargs)
        ret = self.optool.convertOptUni(optuni, parsedsrcfiles)
        return ret

    def manipulator(self):
        return self.optool.manipulator()

    def search(self, origmetric=None):
        ret = OpenTunerTool.search_construct(self, self.optool, origmetric)
        return ret
    #enddef

    def save_final_config(self, configuration):
        self.optool.save_final_config(configuration)
        self.finalresult = self.optool.finalresult
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        logice.info("exec")
        res = self.optool.compile_and_run(desired_result, input, limit)
        return res
    #end def

