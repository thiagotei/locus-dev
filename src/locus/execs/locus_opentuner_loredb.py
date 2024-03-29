#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

from icelib.ice import ICE, argparser as iceargparser, init_logging as iceinit_logging
from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.tools.search.opentunertool_locus import OpenTunerTool, \
                    argparser as tunerargparser
from icelib.tools.search.handlers.loredbhandlers import LoredbPrebuildHandler, \
     LoredbBuildHandler, LoredbEvalHandler, LoredbEvalHandlerOrig, \
     LoredbCheckHandler, LoredbResultHandler, \
     argparser as loreargparser

log = logging.getLogger(__name__)

argparser = argparse.ArgumentParser(add_help=True,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        parents=[iceargparser,
        optlangargparser,
        tunerargparser,
        loreargparser])

def main():
    args = argparser.parse_args() 
    args.rundirpath = iceinit_logging()
    if args.debug:
        logging.root.setLevel(logging.DEBUG)
        #log.setLevel(logging.DEBUG)
#    print "Main running"
    log.debug("Main running!")
    lp = LocusParser(args.optfile, args.debug)
    optuner = OpenTunerTool(args, prebuildhandler=LoredbPrebuildHandler,
                                  buildhandler=LoredbBuildHandler,
                                  evalhandler=LoredbEvalHandler,
                                  checkhandler=LoredbCheckHandler,
                                  resulthandler=LoredbResultHandler)
    ice_inst = ICE(lp, optuner, args, buildhandler=LoredbBuildHandler, 
                                      evalhandler=LoredbEvalHandlerOrig)
    ice_inst.run()

if __name__ == '__main__':
    main()
