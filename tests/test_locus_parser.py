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
import icelib.frontend.optlang.locus.locusast as modlocusast

log = logging.getLogger(__name__)

class Test_locus_parser(unittest.TestCase):

    def test_parse_code(self):
        lp = LocusParser()
#        locustree = lp.parse(locuscode1, True)
        locustree = lp.parse(locuscode1, False)

        checktree = modlocusast.LocusAST()

        argsTiling = [modlocusast.Argument(modlocusast.ID("loop"),modlocusast.Constant(str,"0.0.0")),
                    modlocusast.Argument(modlocusast.ID("factor"),modlocusast.Constant(int,2))]
        funcTiling = modlocusast.FuncCall(modlocusast.ID("Pips.Tiling"),argsTiling)
        retTiling = modlocusast.Return([modlocusast.Constant(str, "2D")])
        block2D = modlocusast.Block([funcTiling, retTiling])
        optseq2d = modlocusast.OptSeqDef(modlocusast.ID("Tile2D"), block2D)
        func = modlocusast.FuncCall(modlocusast.ID("Tile2D"))
        blockcs = modlocusast.Block([func])
        codeseq = modlocusast.CodeSeqDef(modlocusast.ID("matmul"),blockcs)
        assign = modlocusast.AssignStmt(modlocusast.ID("flag"), 
                modlocusast.ListMaker([modlocusast.Constant(int,0),modlocusast.Constant(int,1),
                    modlocusast.Constant(int,2)]))
        checktree.symtable[assign.lvalue.name] = assign
        checktree.symtable[codeseq.id.name] = codeseq
        checktree.symtable[optseq2d.id.name] = optseq2d

#        print "== checktree",checktree
#        for name, node   in  checktree:
#            print node
#        print "== parsedtree",locustree
#        for name, node   in  locustree:
#            print node

        compret = False
        for symid, symrootA in checktree:
#            print "A:",symid,type(symrootA)
            if symid in locustree:
                symrootB = locustree[symid]
#                print "B:",symid,type(symrootB)
                compret = modlocusast.compareLocusASTs(symrootA, symrootB)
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
        checklocustree = lp.parse(checklocuscode3)

        node = locustree["Tile2D"]
        visitor = OrStmtAndParentVisitor()
        visitor.visit(node)

        for p, n in visitor.values:
            p.replace(n, n[1])

        symrootA = checklocustree['Tile2D']
        symrootB = locustree['Tile2D']
        compret = modlocusast.compareLocusASTs(symrootA, symrootB)

        self.assertTrue(compret)

if __name__ == "__main__":
    unittest.main()

class OrStmtVisitor(modlocusast.NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OrStmt(self, node):
#        print "visit_OrBlock", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node

class OrStmtAndParentVisitor(modlocusast.NodeVisitor):

    def __init__(self):
        self.values = []
        self.parent = None

    def generic_visit(self, node):
#        print "visit_OrBlock", type(node)
        if isinstance(node, modlocusast.OrStmt):
#            print type(self.parent), type(node)
            self.values.append((self.parent, node))

        oldparent = self.parent
        self.parent = node
        for c in node:
            self.visit(c)
        self.parent = oldparent
#        print node

class OptionalStmtVisitor(modlocusast.NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OptionalStmt(self, node):
        #print "visit_OptionalStmt", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node

class OrBlockVisitor(modlocusast.NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OrBlock(self, node):
#        print "visit_OrBlock", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node
#endclass OrBlockVisitor

locusoptional1=r'''
OptSeq Tile2D () {
    *Pips.Tiling(loop="0.0.0", factor=2..10);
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
