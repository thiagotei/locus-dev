'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner import Result

from searchtoolinterface import AbstractSearchTool
from icelib.tools.search.opentunertool_locus import OpenTunerTool

argparser = argparse.ArgumentParser(add_help=False)
logice = logging.getLogger(__name__)

class OpenTunerToolLoredb(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.optool = OpenTunerTool(iceargs)
        self.finalresult = self.optool.finalresult

    def convertOptUni(self, inpoptuni, parsedsrcfiles):
        ret = self.optool.convertOptUni(inpoptuni, parsedsrcfiles)
        return ret

    def manipulator(self):
        return self.optool.manipulator()

    def search(self, origmetric=None):
        return self.optool.search(origmetric)
    #enddef

    def save_final_config(self, configuration):
        self.optool.save_final_config(configuration)
        self.finalresult = self.optool.finalresult
        print "hey other ", self.finalresult
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        res = self.optool.compile_and_run(desired_result, input, limit)
        return res
    #end def

