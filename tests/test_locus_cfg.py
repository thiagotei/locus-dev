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
from icelib.frontend.optlang.locus.dataflowopts import ReachingDefs,\
        ConstantProp, ConstantFold, DeadCodeElim, combinedCfgAstOpts
from icelib.backend.interpreter import interpreter, topblkinterpreter
#from icelib.util.misc import Capturing
#import icelib.frontend.optlang.locus.locusast as modlocusast
import icelib.frontend.optlang.locus.optimizer as optimizer
from icelib.backend.genlocus import GenLocus

log = logging.getLogger(__name__)

class Test_locus_cfg(unittest.TestCase):

    def basecall(self, lvl=logging.CRITICAL):
        logging.basicConfig(level=logging.CRITICAL)
        logging.root.setLevel(lvl)
        log.setLevel(lvl)
    ###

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

    def test_ast2cfg_B(self):
        #self.basecall(logging.DEBUG)
        self.basecall()
        lp = LocusParser()
        locustree = lp.parse(locusfftwex2, False)
        locustree.createscope()
        ent = locustree['fftw']
        #ent.show()
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.write(root)
        #LocusCFG.drawcfg(root, "test ast2cfg B")
        self.assertTrue(True)
    ###

    def test_reachdef(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwexDBG")
        #LocusCFG.write(root)
        ReachingDefs.exec(root)
        #ReachingDefs.write(root)

        #
        # Compare the reaching definitions of the 1st instruction of the last node 
        # before the exit node
        #
        bbdict = LocusCFG.dictfycfg(root)
        #ReachingDefs.write(root)
        answerND13 = {x.unqid for x in bbdict[13].stmtsIN[0]}
        correctND13 = {3, 9, 25, 66, 20, 36, 41, 12, 63, 6, 46, 31, 58, 52}
        self.assertEqual(correctND13, answerND13)
        #self.assertEqual(14, len(bbdict[13].stmtsIN[0]))
    ###

    def test_constprop(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex1, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex1 BEF")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #ReachingDefs.write(root)

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex1 AFT")
        #print("props ",props)
        self.assertEqual(props, 8)

        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex BEF")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #ReachingDefs.write(root)

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex AFT")
        #print("props ",props)
        self.assertEqual(props, 7)
    ###

    def test_constfold(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex1, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex1 start")
        #ReachingDefs.write(root)

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex1 constprop")
        self.assertEqual(props, 8)

        folds = ConstantFold.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex1 constprop constfold")
        self.assertEqual(folds, 10)

        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #ReachingDefs.write(root)
        #LocusCFG.drawcfg(root, "locusfftwex start")

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex constprop")
        self.assertEqual(props, 7)

        folds = ConstantFold.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex constprop constfold")
        self.assertEqual(folds, 5)
    ###

    def test_deadcode_A(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #ReachingDefs.write(root)
        #LocusCFG.drawcfg(root, "locusfftwex start")

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex constprop")
        self.assertEqual(props, 7)

        folds = ConstantFold.exec(root)
        #LocusCFG.drawcfg(root, "test_deadcode locusfftwex_cp_cf")
        self.assertEqual(folds, 5)

        deaths = DeadCodeElim.exec(root)
        #LocusCFG.drawcfg(root, "test_deadcode locusfftwex_cp_cf_dce")
        self.assertEqual(deaths, 2)
    ###

    def test_deadcode_B(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex1, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "locusfftwex")
        #LocusCFG.write(root)

        ReachingDefs.exec(root)
        #ReachingDefs.write(root)
        #LocusCFG.drawcfg(root, "locusfftwex start")

        props = ConstantProp.exec(root)
        #LocusCFG.drawcfg(root, "locusfftwex constprop")
        self.assertEqual(props, 8)

        folds = ConstantFold.exec(root)
        #LocusCFG.drawcfg(root, "test_deadcodeB locusfftwex1_cp_cf")
        self.assertEqual(folds, 10)

        deaths = DeadCodeElim.exec(root)
        #LocusCFG.drawcfg(root, "test_deadcodeB locusfftwex1_cp_cf_dce")
        self.assertEqual(deaths, 2)
    ###

    def test_multiopts(self):
        lp = LocusParser()
        locustree = lp.parse(locusfftwex, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "orig_test_multiopts locusfftwex_cp_cf_dce")
        #LocusCFG.write(root)

        rescheck = [[7,5,2],[4,3,2],[3,4,1],[0,0,0]]
        res = []

        it = -1
        while True:
            it += 1
            ReachingDefs.exec(root)
            props = ConstantProp.exec(root)
            folds = ConstantFold.exec(root)
            deaths = DeadCodeElim.exec(root)

            #LocusCFG.drawcfg(root, str(it)+"_test_multiopts locusfftwex_cp_cf_dce")

            res.append([props, folds, deaths])
            #print("props: ", props, "folds: ", folds, "deaths: ", deaths)

            if props == 0 and folds == 0 and deaths == 0:
                break
            #
        ##
        # check results for each iteration
        self.assertEqual(res, rescheck)

        # check number of iterations
        self.assertEqual(it, 3)
    ###

    def test_orblk1(self):
        self.basecall()
        lp = LocusParser()
        locustree = lp.parse(locusORblk1, False)
        ent = locustree['ortst']
        #locustree = lp.parse(locusfftwex1, False)
        #ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "test_orblk1 locus")
        #LocusCFG.write(root)
    ###

    def test_orblk_reachdef(self):
        lp = LocusParser()
        locustree = lp.parse(locusORblk1, False)
        ent = locustree['ortst']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "test_orblk_reachdef locus")
        #LocusCFG.write(root)
        ReachingDefs.exec(root)
        #ReachingDefs.write(root)

        #
        # Compare the reaching definitions of the 1st instruction of the last node 
        # before the exit node
        #
        bbdict = LocusCFG.dictfycfg(root)
        #ReachingDefs.write(root)
        answerND16 = {x.unqid for x in bbdict[16].stmtsIN[0]}
        correctND16 = {82, 74, 62, 68, 79, 3, 6, 57}
        self.assertEqual(correctND16, answerND16)
    ###

    def test_orblk_multiopts(self):
        lp = LocusParser()
        locustree = lp.parse(locusORblk1, False)
        ent = locustree['ortst']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "orig_test_or_multiopts cp_cf_dce")
        #LocusCFG.write(root)

        #rescheck = [[7,5,2],[4,3,2],[3,4,1],[0,0,0]]
        rescheck = [[10,4,1],[7,7,7],[3,3,3],[0,0,0]]
        res = []

        it = -1
        while True:
            it += 1
            ReachingDefs.exec(root)
            props = ConstantProp.exec(root)
            folds = ConstantFold.exec(root)
            deaths = DeadCodeElim.exec(root)

            #LocusCFG.drawcfg(root, str(it)+"_test_or_multiopts cp_cf_dce")

            res.append([props, folds, deaths])
            #print("it: ",it, "props: ", props, "folds: ", folds, "deaths: ", deaths)

            if props == 0 and folds == 0 and deaths == 0:
                break
            #
        ##
        # check results for each iteration
        self.assertEqual(res, rescheck)

        # check number of iterations
        self.assertEqual(it, len(rescheck)-1)

        bbdict = LocusCFG.dictfycfg(root)
        #ReachingDefs.write(root)
        answerND8 = {x.unqid for x in bbdict[8].stmtsIN[0]}
        correctND8 = {31, 34, 14, 26, 6, 9, 3}
        self.assertEqual(correctND8, answerND8)
    ###

    def test_combineastcfg_transf(self):
        """ Avoid making any structural change on the CFG (e.g., dead code elimination),
            so it still usable in the AST level.
            It avoids the implementation of CFG2AST operatio, which I found it dificult.
            What is necessary on CFG is Reaching Definitions.
            The idea here is to ReachDef, ConstProp, ConstFold on CFG but dead code elimination on
            AST level.
        """
        lp = LocusParser()
        locustree = lp.parse(locusORblk1, False)
        ent = locustree['ortst']
        root = LocusCFG.ast2cfg(ent.body)
        #LocusCFG.drawcfg(root, "orig_combineastcfg cp_cf_dce")
        #GenLocus.searchmode(locustree, "orig_omg.locus")

        rescheck = [[10,4,1],[7,7,7],[3,3,3],[0,0,0]]
        res = []

        it = -1
        while True:
            it += 1
            ReachingDefs.exec(root)
            props = ConstantProp.exec(root)
            folds = ConstantFold.exec(root)
            #LocusCFG.drawcfg(root, str(it)+"_combineastcfg cp_cf_dce")
            dcec = optimizer.DeadCodeEliminationConsts(ent.body)
            deaths = dcec.execute() 

            #GenLocus.searchmode(locustree, str(it)+"_omg.locus")

            res.append([props, folds, deaths])
            #print("it: ",it, "props: ", props, "folds: ", folds, "deaths: ", deaths)

            if props == 0 and folds == 0 and deaths == 0:
                break
            #
            root = LocusCFG.ast2cfg(ent.body)
        ##

        # check results for each iteration
        self.assertEqual(res, rescheck)

        # check number of iterations
        self.assertEqual(it, len(rescheck)-1)
    ###

    def test_combineastcfg_problemA(self):
        self.basecall(logging.DEBUG)
        lp = LocusParser()
        locustree = lp.parse(problematicA, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        LocusCFG.drawcfg(root, "orig_problematicA cp_cf_dce")
        
        locustree = lp.parse(problematicB, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        LocusCFG.drawcfg(root, "orig_problematicB cp_cf_dce")

        locustree = lp.parse(problematicC, False)
        ent = locustree['fftw']
        root = LocusCFG.ast2cfg(ent.body)
        LocusCFG.drawcfg(root, "orig_problematicC cp_cf_dce")
    ###
#endclass

locusORblk2=r'''
OptSeq ortst() {
    n = 1024;
    {
        print "A Block";
    } OR {
        print "B Block";
    } OR {
        print "C Block";
    }
    print "Final";
}
'''

locusORblk1=r'''
OptSeq ortst() {
    n = 1024;
    threshindir = 256;
    {
        newr = 4;
        newm = n / newr;
        if (newm > 1) {
            indirUsed = False;

            if (newm >= threshindir) {
                id = newid;
                newid = id + "4";
                indirUsed = True;
            }

            print "recdft id: "+id+" newid: "+newid;

            if (indirUsed == True) {
                print "IndirEpilogue Used!";

            }
        }

    } OR {
        newr = 8;
        newm = n / newr;
        if (newm > 1) {
            indirUsed = False;

            if (newm >= threshindir) {
                id = newid;
                newid = id + "8";
                indirUsed = True;
            }

            print "recdft id: "+id+" newid: "+newid;

            if (indirUsed == True) {
                print "IndirEpilogue Used!";

            }
        } elif newm == 0 {
            print "Ahhhh elif newm == 0";
        } else {
            print "Ahhhh else Cammon!";
        }

    } OR {
        newr = 2;
        newm = n / newr;
        if (newm > 1) {
            indirUsed = False;

            if (newm >= threshindir) {
                id = newid;
                newid = id + "2";
                indirUsed = True;
            }

            print "recdft id: "+id+" newid: "+newid;

            if (indirUsed == True) {
                print "IndirEpilogue Used!";
            }
        } else {
            print "First else Eita";
        }
    }
    if n == 1024 {
        print "Finished!!";
    } else {
        print "Also Finished!!";
    }
}
'''

locusfftwex2=r'''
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
    if n == 1024 {
        print "Finished!!";
    } else {
        print "Also Finished!!";
    }
}
'''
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

problematicC=r'''
OptSeq fftw()
{
  CallMethodFftw.ProlDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
  {
    {
      CallMethodFftw.T3fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
    }
  }
  recdft(16, 4, 64, 2, "_t1", "_t12", 2);
  CallMethodFftw.EpilDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
}
'''

problematicB=r'''
OptSeq fftw()
{
  CallMethodFftw.ProlDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
  {
    {
      CallMethodFftw.T1fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
    }
    OR
    {
      CallMethodFftw.T2fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
    }
    OR
    {
      CallMethodFftw.T3fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
    }
  }
  recdft(16, 4, 64, 2, "_t1", "_t12", 2);
  CallMethodFftw.EpilDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
}
'''

problematicA=r'''
OptSeq fftw()
{
  nsuf = 1;
  id = "_t1";
  parid = "_t";
  vecrnk = 1;
  prevn = 256;
  r = 4;
  n = 64;
  {
    {
      newnum = 2;
      {
	newid = "_t12";
	newvecrnk = 2;
	oldid = "_t1";
	oldparid = "_t";
	newr = 4;
	newm = 16;
	{
	  CallMethodFftw.ProlDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
	  {
	    {
	      CallMethodFftw.T1fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
	    }
	    OR
	    {
	      CallMethodFftw.T2fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
	    }
	    OR
	    {
	      CallMethodFftw.T3fv_4 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
	    }
	  }
	  recdft(16, 4, 64, 2, "_t1", "_t12", 2);
	  CallMethodFftw.EpilDftCt (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
	}
      }
    }
    OR
    {
      newid = "_t12";
      oldid = "_t1";
      oldparid = "_t";
      {
	CallMethodFftw.N1fv_64 (paridarg="_t", idarg="_t1", childid="_t12", buffer="fftreplacement.txt");
      }
    }
  }
}
'''

if __name__ == "__main__":
    unittest.main()


