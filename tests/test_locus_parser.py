'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import re, unittest, sys, logging, itertools, os

from icelib.frontend.optlang.locus.locusparser import LocusParser
import icelib.frontend.optlang.locus.locusast as modlocusast

log = logging.getLogger(__name__)

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

class Test_locus_parser(unittest.TestCase):

    def test_parse_code(self):
        lp = LocusParser()
        locustree = lp.parse(locuscode2, False)

        checktree = modlocusast.LocusAST()

        argsTiling = [modlocusast.Argument("loop","0.0.0"),
                    modlocusast.Argument("factor",2)]
        funcTiling = modlocusast.FuncCall("Pips.Tiling",argsTiling)
        retTiling = modlocusast.Return(["2D"])
        block2D = modlocusast.Block([funcTiling, retTiling])
        optseq2d = modlocusast.OptSeqDef("Tile2D", block2D)
        func = modlocusast.FuncCall("Tile2D")
        blockcs = modlocusast.Block([func])
        codeseq = modlocusast.CodeSeqDef("matmul",blockcs)
        assign = modlocusast.AssignStmt("flag", [0,1,2])
        checktree.symtable[assign.lvalue] = assign
        checktree.symtable[codeseq.name] = codeseq
        checktree.symtable[optseq2d.name] = optseq2d

#        print "== checktree",checktree
#        for name, node   in  checktree:
#            print node
#        print "== parsedtree",locustree
#        for name, node   in  locustree:
#            print node

        if checktree == locustree:
            log.info("** Equal")
        else:
            log.info("** Different")

if __name__ == "__main__":
    unittest.main()

locuscode1=r'''
flag = [0, 1, 2];
OptSeq Tile2D () {
    Pips.Tiling(loop="0.0.0", factor=2);
    return "2D";
}
CodeSeq matmul {
    Tile2D();
    i = flag +2;
}'''

locuscode2=r'''
flag = [0, 1, 2];
OptSeq Tile2D () {
    Pips.Tiling(loop="0.0.0", factor=2);
    {
        i = H + 2;
        j = flat * 3;
    }
    { {a = b * 10;} OR { j = z + 1;} } OR { c = d * 20; }
    z = x * w;
    return "2D";
}
CodeSeq matmul {
    Tile2D();
}'''
