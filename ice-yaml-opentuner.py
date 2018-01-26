#!/usr/bin/env python

import argparse

import icelib.ice
import icelib.frontend.optlang.synyaml.yamlparser
import icelib.tools.search.opentunertool

from icelib.ice import ICE
from icelib.frontend.optlang.synyaml.yamlparser import YamlParser
from icelib.tools.search.opentunertool import OpenTunerTool

argparser = argparse.ArgumentParser(add_help=True,
        parents=[icelib.ice.argparser,
                icelib.frontend.optlang.synyaml.yamlparser.argparser,
                 icelib.tools.search.opentunertool.argparser])


if __name__ == '__main__':
    print "Main running"
    args = argparser.parse_args() 
    yl = YamlParser(args.tuningfile) 
    optuner = OpenTunerTool()
    ice_inst = ICE(yl, optuner, args)
    ice_inst.run()
