#!/usr/bin/env python

# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import argparse
import logging

import icelib.ice
import icelib.frontend.optlang.synyaml.yamlparser
import icelib.tools.search.opentunertool

from icelib.ice import ICE
from icelib.frontend.optlang.synyaml.yamlparser import YamlParser
from icelib.tools.search.opentunertool import OpenTunerTool

log = logging.getLogger('Ice-Yaml-Opentuner')

argparser = argparse.ArgumentParser(add_help=True,
        parents=[icelib.ice.argparser,
                icelib.frontend.optlang.synyaml.yamlparser.argparser,
                 icelib.tools.search.opentunertool.argparser])


if __name__ == '__main__':
    icelib.ice.init_logging()
#    print "Main running"
    log.info("Main running!")
    args = argparser.parse_args() 
    yl = YamlParser(args.tuningfile) 
    optuner = OpenTunerTool(args)
    ice_inst = ICE(yl, optuner, args)
    ice_inst.run()
