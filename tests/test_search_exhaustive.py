'''

@author: thiago
'''

import re, unittest, sys, logging, itertools, os
#import chocolate as choco
import argparse

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

from icelib.ice import ICE, argparser as iceargparser
from icelib.frontend.optlang.optlanginterface import argparser as optlangargparser
from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.tools.search.exhaustivetool_locus import ExhaustiveTool
from icelib.tools.search.searchtoolinterface import argparser as absstparser
import basetest_search as baseS

log = logging.getLogger(__name__)

argparser = argparse.ArgumentParser(add_help=True,
        parents=[iceargparser,
        optlangargparser,
        absstparser])

class Test_search_exhaustive(unittest.TestCase):

    def basecall(self, srccodepath="./blah.locus", locuspath="./blah.c", lvl=logging.CRITICAL):
        logging.basicConfig(level=lvl)
        logging.root.setLevel(lvl)
        log.setLevel(lvl)
        args = argparser.parse_args(
                ['-t',locuspath,'-f',srccodepath,'-o','suffix','-u','.ice'])
                #[])
        return args
    ###

    def test_convonly(self):
        args = self.basecall(lvl=logging.INFO)#(lvl=logging.CRITICAL)
        lp = LocusParser()
        locustree = lp.parse(baseS.locuscode1, False)
        optuner = ExhaustiveTool(args)
        parsedsrcfiles = None
        coregorighashes = None
        optuner.convertOptUni(locustree, parsedsrcfiles, coregorighashes)
        print(optuner.space)
        for x in optuner.space:
            print(x)

        import itertools
        mytest = optuner.space #[:0]
        for y in itertools.product(*mytest):
            print(y)

        log.info("Finished")
    ###

####

if __name__ == "__main__":
    unittest.main()
