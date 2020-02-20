'''

@author: thiago
'''

import re, unittest, sys, logging, itertools, os

#import test_locus_parser as tlo

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.frontend.optlang.locus.locuscfg import LocusCFG
from icelib.frontend.optlang.locus.dataflowopts import ReachingDefs
from icelib.frontend.optlang.locus.locusvisitor import OptionalStmtVisitor,\
        OrBlockVisitor, OrStmtVisitor, OrStmtAndParentVisitor, GenericVisitor, GenericVisitorWScope
from icelib.backend.interpreter import interpreter,topblkinterpreter
#from icelib.util.misc import Capturing
#import icelib.frontend.optlang.locus.locusast as modlocusast
#import icelib.frontend.optlang.locus.optimizer as optimizer

log = logging.getLogger(__name__)

class Test_locus_cfg(unittest.TestCase):

    def test_ast2cfg(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        locustree.createscope()
        ent = locustree['fftw']
        #ent.show()
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.write(root)
        #LocusCFG.drawcfg(root, "locusfftwex")

        locustree = lp.parse(locusfftwex1, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex1")
        #LocusCFG.write(root)
        self.assertTrue(True)
    ###

    def test_reachdef(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        LocusCFG.drawcfg(root, "locusfftwex")
        #LocusCFG.write(root)
        ReachingDefs.exec(root)
        #ReachingDefs.write(root)
        self.assertTrue(True)
    ###

#endclass

locusfftwex1=r'''
OptSeq fftw() {
    threshindir = 32;
    n = 128;
    id = "t";
    vecrnk = 0;
    if (n > 0) {
        newid = id + "1";
        newvecrnk = vecrnk + 1;
    }
    print "recdft id: "+id+" newid: "+newid;
    if (vecrnk > 0) {
        newid = id + "2";
        newvecrnk = vecrnk + 2;
    } else {
        print "First else Eita";
    }
    print "final id: "+id+" newid: "+newid;
}
'''

locusfftwex=r'''
OptSeq fftw() {
    threshindir = 32;
    n = 128;
    id = "t";
    vecrnk = 0;
    if (n > 0) {
        newid = id + "1";
        newvecrnk = vecrnk + 1;
        if (vecrnk > 1) {
           id = newid;
           newid = id + "2";
        }

        newr = 4;
        newm = n / newr;
        if (newm > 1) {
            indirUsed = False;

            if (newm >= threshindir) {
                id = newid;
                newid = id + "3";
                indirUsed = True;
            }

            print "recdft id: "+id+" newid: "+newid;

            if (indirUsed == True) {
                print "IndirEpilogue Used!";

            }
        }
    }
}
'''



if __name__ == "__main__":
    unittest.main()


