#!/usr/bin/env python

import argparse
from icelib.ice import ICE

import icelib.frontend.optlang.synyaml.yamlparser
import icelib.tools.search.opentunertool

from icelib.frontend.optlang.synyaml.yamlparser import YamlParser
from icelib.tools.search.opentunertool import OpenTunerTool

argparser = argparse.ArgumentParser(add_help=True, parents=[icelib.frontend.optlang.synyaml.yamlparser.argparser, icelib.tools.search.opentunertool.argparser])


if __name__ == '__main__':
    print "Main running"
    args = argparser.parse_args() 
    yl = YamlParser(args.tuningfile) 
    optuner = OpenTunerTool()
    ice_inst = ICE(yl, optuner)
    ice_inst.run()
