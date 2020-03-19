'''

@author: thiago
'''

import re, unittest, sys, logging, itertools, os
import argparse

#import test_locus_parser as tlo

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

from icelib.ice import ICE, argparser as iceargparser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.tools.search.chocoopttool_locus import ChocoOptTool
from icelib.tools.search.searchtoolinterface import argparser as absstparser
import basetest_search as baseS

log = logging.getLogger(__name__)

argparser = argparse.ArgumentParser(add_help=True,
        parents=[iceargparser,
        optlangargparser,
        absstparser])

class Test_search_choco(unittest.TestCase):

    def basecall(self, srccodepath="./blah.locus", locuspath="./blah.c", lvl=logging.CRITICAL):
        logging.basicConfig(level=logging.CRITICAL)
        logging.root.setLevel(lvl)
        log.setLevel(lvl)
        args = argparser.parse_args(
                ['-t',locuspath,'-f',srccodepath,'-o','suffix','-u','.ice'])
                #[])
        return args
    ###

    def test_convonly(self):
        print("Eita")
        args = self.basecall(lvl=logging.DEBUG)
        lp = LocusParser()
        locustree = lp.parse(baseS.locuscode1, False)
        optuner = ChocoOptTool(args)
        parsedsrcfiles = None
        coregorighashes = None
        optuner.convertOptUni(locustree, parsedsrcfiles, coregorighashes)
        log.info("Finished")
    ###

####

if __name__ == "__main__":
    unittest.main()


