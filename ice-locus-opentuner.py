#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

from icelib.ice import ICE, argparser as iceargparser, init_logging as iceinit_logging
from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.tools.search.opentunertool import OpenTunerTool, \
                    argparser as tunerargparser

log = logging.getLogger('Ice-Yaml-Opentuner')

argparser = argparse.ArgumentParser(add_help=True,
        parents=[iceargparser,
        optlangargparser,
        tunerargparser])

if __name__ == '__main__':
    iceinit_logging()
#    print "Main running"
    log.info("Main running!")
    args = argparser.parse_args() 
    lp = LocusParser(args.optfile) 
    optuner = OpenTunerTool(args)
    ice_inst = ICE(lp, optuner, args)
    ice_inst.run()
