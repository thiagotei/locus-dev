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
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT

argparser = argparse.ArgumentParser(add_help=False)
logice = logging.getLogger(__name__)

class OpenTunerToolLoredb(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.optool = OpenTunerTool(iceargs)
        self.finalresult = self.optool.finalresult
        AbstractSearchTool.__init__(self, "OpenTuner")

        logice.info("Number of tests: %d",self.optool.iceargs.ntests)

        MeasurementInterface.__init__(self, self.optool.otargs)

    def convertOptUni(self, inpoptuni, parsedsrcfiles):
        ret = self.optool.convertOptUni(inpoptuni, parsedsrcfiles)
        return ret

    def manipulator(self):
        return self.optool.manipulator()

    def search(self, origmetric=None):
        from opentuner.tuningrunmain import TuningRunMain
        logice.info("Search other {}".format( self.finalresult))
        #self.parsedsrcfiles = parsedsrcfiles
        #self.origmetric = origmetric
        self.optool.origmetric = origmetric
        logice.info("Orig metric {}.".format(self.optool.origmetric))

        prebuildcmd = self.optool.optuni.search.prebuildcmd
        if prebuildcmd is not None and\
            self.optool.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            logice.info("Pre-Building... {}".format(prebuildcmd))
            prebuildres = self.call_program(prebuildcmd)
            if prebuildres['returncode']:
                logice.error("\nstdout: {}\nstderr: "
                        "{}".format(prebuildres['stdout'],prebuildres['stderr']))
                raise RuntimeError("Problems on Pre-buildcmd! Ending search...")
            #endif
        #endif

        # Opentuner adds their own handlers, which is not nice.
        # So, I save and add my handlers back.
        myhandlers = logging.getLogger().handlers
        savedhandlers = []
        for han in myhandlers:
            savedhandlers.append(han)

        self.optool._trm = TuningRunMain(self, self.optool.otargs)

        otunerhandlers = logging.getLogger().handlers
        for han in otunerhandlers:
            han.setLevel(logging.CRITICAL)

        #root = logging.getLogger()
        #root.setLevel(logging.DEBUG)

        for han in savedhandlers:
            logging.getLogger().addHandler(han)
            if self.optool.iceargs.debug:
                han.setLevel(logging.DEBUG)

        if self.optool.iceargs.debug:
            logice.setLevel(logging.DEBUG)
        #print "logice level", logice.getEffectiveLevel()

        # Go for search!
        oh = self.optool._trm.main()

        return self.optool._trm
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

