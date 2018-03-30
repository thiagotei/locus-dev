'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import re, unittest, sys, logging, itertools, os

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

from icelib.frontend.optlang.locus.locusparser import LocusParser
from icelib.frontend.optlang.locus.locusvisitor import OptionalStmtVisitor,\
        OrBlockVisitor, OrStmtVisitor, OrStmtAndParentVisitor
import icelib.frontend.optlang.locus.locusast as modlocusast

log = logging.getLogger(__name__)

class Test_locus_parser(unittest.TestCase):

    def test_parse_code(self):
        lp = LocusParser()
#        locustree = lp.parse(locuscode1, True)
        locustree = lp.parse(locuscode1, False)

        checktree = modlocusast.LocusAST(scope=modlocusast.Scope())

        argsTiling = [modlocusast.Argument(modlocusast.ID("loop"),modlocusast.Constant(str,"0.0.0")),
                    modlocusast.Argument(modlocusast.ID("factor"),modlocusast.Constant(int,2))]
        funcTiling = modlocusast.FuncCall(modlocusast.ID("Pips.Tiling"),argsTiling)
        retTiling = modlocusast.Return([modlocusast.Constant(str, "2D")])
        block2D = modlocusast.Block([funcTiling, retTiling])
        optseq2d = modlocusast.OptSeqDef(modlocusast.ID("Tile2D"), block2D)
        func = modlocusast.FuncCall(modlocusast.ID("Tile2D"))
        blockcs = modlocusast.Block([func])
        codeseq = modlocusast.CodeSeqDef(modlocusast.ID("matmul"),blockcs)
        assign = modlocusast.AssignStmt(modlocusast.AssignStmt.EQUAL,modlocusast.ID("flag"), 
                modlocusast.ListMaker([modlocusast.Constant(int,0),modlocusast.Constant(int,1),
                    modlocusast.Constant(int,2)]))
        checktree[assign.lvalue.name] = assign
        checktree[codeseq.id.name] = codeseq
        checktree[optseq2d.id.name] = optseq2d

#        print "== checktree",checktree
#        for name, node   in  checktree:
#            print node
#        print "== parsedtree",locustree
#        for name, node   in  locustree:
#            print node

        compret = False
        for symid, symrootA in checktree.iteritems():
#            print "A:",symid,type(symrootA)
            if symid in locustree:
                symrootB = locustree[symid]
#                print "B:",symid,type(symrootB)
                compret = modlocusast.compareLocusASTs(symrootA, symrootB)#symrootA == symrootB
                if not compret:
                    break
            else:
                compret = False
                break

        self.assertTrue(compret)

    def test_ast_orblockvisitor(self):
        lp = LocusParser()
        locustree = lp.parse(locuscode2, False)
#        for name, node in locustree:
#            print node

        node = locustree["Tile2D"]
        visitor = OrBlockVisitor()
        visitor.visit(node)

        self.assertEqual(len(visitor.values), 2)

    def test_ast_orstmtvisitor(self):
        lp = LocusParser()
        locustree = lp.parse(locuscode3, False)
#        for name, node in locustree:
#            print node

        node = locustree["Tile2D"]
        visitor = OrStmtVisitor()
        visitor.visit(node)

        self.assertEqual(len(visitor.values), 3)

    def test_ast_optionalstmt(self):
        lp = LocusParser()
        locustree = lp.parse(locusoptional1, False)

#        for name, node in locustree:
#            print node

        node = locustree["matmul"]
        visitor = OptionalStmtVisitor()
        visitor.visit(node)

        node = locustree["Tile2D"]
        visitor2 = OptionalStmtVisitor()
        visitor2.visit(node)

        self.assertEqual(len(visitor.values)+len(visitor2.values), 3)

    def test_ast_selectorstmt(self):
        lp = LocusParser()
        locustree = lp.parse(locuscode3, False)
        checklocustree = lp.parse(checklocuscode3, False)

        node = locustree["Tile2D"]
        visitor = OrStmtAndParentVisitor()
        visitor.visit(node)

        for p, n in visitor.values:
            p.replace(n, n[1])

        symrootA = checklocustree['Tile2D']
        symrootB = locustree['Tile2D']
        compret = modlocusast.compareLocusASTs(symrootA, symrootB)#symrootA == symrootB

        self.assertTrue(compret)

    def test_searchable_types(self):
        lp = LocusParser()
        locustree = lp.parse(locussearchable1, False)

        argsTiling =[modlocusast.Argument(modlocusast.ID("factor"),
            modlocusast.SearchInteger(modlocusast.RangeExpr(
                modlocusast.Constant(int, 2),modlocusast.Constant(int,10))))]
        func = modlocusast.FuncCall(modlocusast.ID("Tiling"),argsTiling)
        assA = modlocusast.AssignStmt(modlocusast.AssignStmt.EQUAL,
                modlocusast.ID("a"),
                modlocusast.SearchPowerOfTwo(modlocusast.RangeExpr(modlocusast.Constant(int,2),modlocusast.Constant(int,1024))))
        assB = modlocusast.AssignStmt(modlocusast.AssignStmt.EQUAL,
                modlocusast.ID("b"),
                modlocusast.SearchEnum([modlocusast.Constant(str,"O1"),modlocusast.Constant(str,"O2"),
                    modlocusast.Constant(str,"O3")]))
        blockcs = modlocusast.Block([func, assA, assB])
        codeseq = modlocusast.CodeSeqDef(modlocusast.ID("jungle"),blockcs)
        assign = modlocusast.AssignStmt(modlocusast.AssignStmt.EQUAL,
                modlocusast.ID("globalvar"), 
                modlocusast.SearchEnum([modlocusast.Constant(int,1),modlocusast.Constant(int,2),
                    modlocusast.Constant(int,3),modlocusast.Constant(int,4)]))
        #print "%%%"
        #codeseq.show()
        compret = modlocusast.compareLocusASTs(codeseq, locustree[codeseq.id.name] )
        self.assertTrue(compret)
        compret = modlocusast.compareLocusASTs(assign,
            locustree[assign.lvalue.name] )
        self.assertTrue(compret)

locussearchable1=r'''
globalvar = enum(1,2,3,4);
CodeSeq jungle {
    Pips.Tiling(factor=integer(2..10));
    a = poweroftwo(2..1024);
    b = enum("O1", "O2", "O3");
}'''

locusoptional1=r'''
OptSeq Tile2D () {
    *Pips.Tiling(loop="0.0.0", factor=integer(2..10));
}
CodeSeq matmul {
    *Tile2D(); *i = t +1;
}'''

locuscode1=r'''
flag = [0, 1, 2];
OptSeq Tile2D () {
    Pips.Tiling(loop="0.0.0", factor=2);
    return "2D";
}
CodeSeq matmul {
    Tile2D();
#    i = flag +2;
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

locuscode3=r'''
flag = [0, 1, 2];
OptSeq Tile2D () {
    Pips.Tiling(loop="0.0.0", factor=2);
    {
        i = H + 2;
        Pips.Unroll() OR j = flat * 3;
    }
    { a = b * 10 OR j = z + 1; } OR { c = d * 20; }
    RoseUiuc.stripmine() OR Moya.runtime();
    return "2D";
}
CodeSeq matmul {
    Tile2D();
}'''

checklocuscode3=r'''
flag = [0, 1, 2];
OptSeq Tile2D () {
    Pips.Tiling(loop="0.0.0", factor=2);
    {
        i = H + 2;
        j = flat * 3;
    }
    { j = z + 1; } OR { c = d * 20; }
    Moya.runtime();
    return "2D";
}
CodeSeq matmul {
    Tile2D();
}'''

if __name__ == "__main__":
    unittest.main()


