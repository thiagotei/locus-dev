#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

from icelib.ice import ICE, argparser as iceargparser, init_logging as iceinit_logging
from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.tools.search.opentunertool_locus_LOREdb import OpenTunerToolLoredb, \
                    argparser as tunerargparser

log = logging.getLogger(__name__)

argparser = argparse.ArgumentParser(add_help=True,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        parents=[iceargparser,
        optlangargparser,
        tunerargparser])

if __name__ == '__main__':
    args = argparser.parse_args() 
    args.rundirpath = iceinit_logging()
    if args.debug:
        logging.root.setLevel(logging.DEBUG)
        #log.setLevel(logging.DEBUG)
#    print "Main running"
    log.debug("Main running!")
    lp = LocusParser(args.optfile, args.debug)
    #optuner = OpenTunerToolLoredb(args)
    optuner = OpenTunerTool(args)
    ice_inst = ICE(lp, optuner, args)
    ice_inst.run()
