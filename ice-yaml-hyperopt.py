#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

from icelib.ice import ICE, argparser as iceargparser, init_logging as iceinit_logging
from icelib.frontend.optlang.synyaml.yamlparser import YamlParser, argparser as\
            yamlargparser
from icelib.tools.search.hyperopttool import HyperOptTool, argparser as hyopargparser

log = logging.getLogger('Ice-Yaml-Hyperopt')

argparser = argparse.ArgumentParser(add_help=True,
        parents=[iceargparser,
                yamlargparser,
                 hyopargparser])


if __name__ == '__main__':
    iceinit_logging()
#    print "Main running"
    log.info("Main running!")
    args = argparser.parse_args() 
    yl = YamlParser(args.tuningfile) 
    search = HyperOptTool(args)
    ice_inst = ICE(yl, search, args)
    ice_inst.run()
