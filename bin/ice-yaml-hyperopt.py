#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

from icelib.ice import ICE, argparser as iceargparser, init_logging as iceinit_logging
from icelib.frontend.optlang.synyaml.yamlparser import YamlParser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.tools.search.hyperopttool_yaml import HyperOptTool, argparser as hyopargparser

log = logging.getLogger('Ice-Yaml-Hyperopt')

argparser = argparse.ArgumentParser(add_help=True,
        parents=[iceargparser,
                optlangargparser,
                 hyopargparser])


if __name__ == '__main__':
    args = argparser.parse_args() 
    iceinit_logging()
    if args.debug:
        logging.root.setLevel(logging.DEBUG)
#    print "Main running"
    log.info("Main running!")
    yl = YamlParser(args.optfile) 
    search = HyperOptTool(args)
    ice_inst = ICE(yl, search, args)
    ice_inst.run()
