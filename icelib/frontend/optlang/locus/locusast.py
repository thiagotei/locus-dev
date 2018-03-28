'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:
import itertools, logging

log = logging.getLogger("LocusAST")

class LocusAST(object):

#    def __init__(self, codeseq={}, optseq={}, _vars={}, searchdef=None):
#        self.codeseq = codeseq
#        self.optseq = optseq
#        self.vars = _vars
    def __init__(self, symtable=None, searchdef=None):
        self.symtable = symtable or {}
        self.searchdef = searchdef

    def __iter__(self):
        return self.symtable.iteritems()

    def __contains__(self, key):
        return key in self.symtable

    def __getitem__(self, key):
        return self.symtable[key]

def compareLocusASTs(ast1, ast2):

#    compare all childre by each node.
    for n1, n2 in itertools.izip(ast1, ast2):
#        print "*** ",type(n1),type(n2), "parent", type(ast1)
        if n1 != n2:
#            print "different!"
            log.info("%s != %s",type(n1), type(n2))
            return False
        # do not go recursive if they are terminals
        elif isinstance(n1, Constant) or\
            isinstance(n1, ID):
#            print "equal (terminal)!"
            continue
        else:
#            print "children!"
            if not compareLocusASTs(n1, n2):
#                print "different! after compare"
                return False
#            else:
#                print "equal (non-terminal)"
    return True


#end compareLocusASTs

class LocusNode(object):

    def __init__(self):
        pass

    def children(self):
        """ A sequence of all children that are Nodes
        """
        pass

    # Compare the two nodes fields.
    def __eq__(self, other):
        if type(self) != type(other):
            return False
        sefields = self.children()
        otfields = other.children()
        if len(sefields) != len(otfields):
            return False
        for s, o in itertools.izip(sefields, otfields):
            if type(s) != type(o):
                return False
            if isinstance(s, list):
                if len(s) != len(o):
                    return False
            elif isinstance(s, str) or\
                isinstance(s, unicode) or\
                isinstance(s, int):
                #This check fields of the node.
                if s != o:
                    return False
        return True

    def __ne__(self, other):
        return not self == other

class NodeVisitor(object):
    """ Based on pycparser by Eli Bendersky.
        A base NodeVisitor class for visiting c_ast nodes.
        Subclass it and define your own visit_XXX methods, where
        XXX is the class name you want to visit with these
        methods.
        For example:
        class ConstantVisitor(NodeVisitor):
            def __init__(self):
                self.values = []
            def visit_Constant(self, node):
                self.values.append(node.value)
        Creates a list of values of all the constant nodes
        encountered below the given node. To use it:
        cv = ConstantVisitor()
        cv.visit(node)
        Notes:
        *   generic_visit() will be called for AST nodes for which
            no visit_XXX method was defined.
        *   The children of nodes for which a visit_XXX was
            defined will not be visited - if you need this, call
            generic_visit() on the node.
            You can use:
                NodeVisitor.generic_visit(self, node)
        *   Modeled after Python's own AST visiting facilities
            (the ast module of Python 3.0)
    """

    _method_cache = None

    def visit(self, node):
        """ Visit a node.
        """

        if self._method_cache is None:
            self._method_cache = {}

        visitor = self._method_cache.get(node.__class__.__name__, None)
        if visitor is None:
            method = 'visit_' + node.__class__.__name__
            visitor = getattr(self, method, self.generic_visit)
            self._method_cache[node.__class__.__name__] = visitor

        return visitor(node)

    def generic_visit(self, node):
        """ Called if no explicit visitor function exists for a
            node. Implements preorder visiting of the node.
        """
        #print "generic_visit", type(node)
        for c in node:
            self.visit(c)

#endclass NodeVisitor

class MainDef(LocusNode):

    def __init__(self):
        raise NotImplementedError()

class OptionalStmt(LocusNode):

    def __init__(self, stmt=None):
        self.stmt = stmt

    def __str__(self):
        ret = "OptionalStmt:"
        ret += "\n" + str(self.stmt)
        return ret

    def __iter__(self):
        if self.stmt is not None:
            yield self.stmt

    def children(self):
        nodelist = []
        if self.stmt is not None: nodelist.append(("stmt", self.stmt))
        return tuple(nodelist)

class ID(LocusNode):

    def __init__(self, name=None):
        self.name = name

    def __str__(self):
        return str(self.name)

    def __iter__(self):
        return
        yield

    def children(self):
        nodelist = []
        return tuple(nodelist)

    def __eq__(self, other):
        return self.name == other.name

    def __ne__(self, other):
        return not self == other

class Constant(LocusNode):

    def __init__(self, _type=None, value=None):
        self.type = _type
        self.value = value

    def __str__(self):
        return str(self.value)

    def __iter__(self):
        return
        yield

    def children(self):
        nodelist = []
        return tuple(nodelist)

    def __eq__(self, other):
#        print "Constant eq: ", self.value, type(self.value),"|", other.value, type(self.value)
        return self.value == other.value

    def __ne__(self, other):
        return not self == other

class RangeExpr(LocusNode):

    def __init__(self, _min=None, _max=None, step=ID(1)):
        self.min = _min
        self.max = _max
        self.step = step

    def __str__(self):
        return str(self.min)+".."+str(self.max)+".."+str(self.step)

    def __iter__(self):
        if self.min is not None:
            yield self.min
        if self.max is not None:
            yield self.max
        if self.step is not None:
            yield self.step

    def children(self):
        nodelist = []
        if self.min is not None: nodelist.append(("min", self.min))
        if self.max is not None: nodelist.append(("max", self.max))
        if self.stop is not None: nodelist.append(("step", self.step))
        return tuple(nodelist)

class Argument(LocusNode):

    def __init__(self, name=None, expr=None):
        self.name = name
        self.expr = expr

    def __str__(self):
        if self.name:
            ret = str(self.name)+"="+str(self.expr)
        else:
            ret = str(self.expr)
        return ret

    def __iter__(self):
        if self.name is not None:
            yield self.name
        if self.expr is not None:
            yield self.expr

    def children(self):
        nodelist = []
        if self.name is not None: nodelist.append(("name", self.name))
        if self.expr is not None: nodelist.append(("expr", self.expr))
        return tuple(nodelist)

class Return(LocusNode):

    def __init__(self, exprs=None):
        self.exprs = exprs or []

    def __str__(self):
        ret = "return " + ", ".join(map(str, self.exprs))
        return ret

    def __iter__(self):
        for child in self.exprs:
            yield child

    def children(self):
        nodelist = []
        if self.exprs is not None: nodelist.append(("exprs", self.exprs))
        return tuple(nodelist)

#    def __eq__(self, other):
#        return len(self.exprs) == len()

#    def __ne__(self, other):

#    def __lt__(self, other):

class ArgList(LocusNode):

    def __init__(self, args=None):
        self.args = args or []

    def __str__(self):
        if self.args:
            a = map(str,self.args)
            ret = ", ".join(a)
        else:
            ret = ""
        return ret

    def __iter__(self):
        for child in self.args:
            yield child

    def children(self):
        nodelist = []
        if self.args is not None: nodelist.append(("args", self.args))
        return tuple(nodelist)

class FuncCall(LocusNode):

    def __init__(self, name=None, arglist=None):
        self.name = name
        self.arglist = arglist or []

    def __str__(self):
        ret = str(self.name)
        if self.arglist is not None:
            ret += " ("+", ".join(map(str,self.arglist))+")"
        else:
            ret += " ()"
        return ret

    def __iter__(self):
        if self.name is not None:
            yield self.name
        for arg in self.arglist:
            yield arg

    def children(self):
        nodelist = []
        if self.name is not None: nodelist.append(("name", self.name))
        if self.arglist is not None: nodelist.append(("arglist", self.arglist))
        return tuple(nodelist)

class BinaryOp(LocusNode):
    ADD = "+"
    SUB = "-"
    MUL = "*"
    AND = "&&"
    OR = "||"
    BAND = "&"
    BOR = "|"

    def __init__(self, op=None, left=None, right=None):
        self.op = op
        self.left = left
        self.right = right

    def __str__(self):
        ret = ""
        if self.left is not None:
            ret += str(self.left)+" "
        if self.op is not None:
            ret += str(self.op)+" "
        if self.right is not None:
            ret += str(self.right)
        return ret

    def __iter__(self):
        if self.left is not None:
            yield self.left
        if self.right is not None:
            yield self.right

    def children(self):
        nodelist = []
        if self.op is not None: nodelist.append(("op", self.op))
        if self.left is not None: nodelist.append(("left", self.left))
        if self.right is not None: nodelist.append(("right", self.right))
        return tuple(nodelist)

class ListMaker(LocusNode):
    def __init__(self, values=None):
        self.values = values or []

    def __str__(self):
        return "["+", ".join(map(str,self.values))+"]"

    def __iter__(self):
        for v in self.values:
            yield v

    def children(self):
        nodelist = []
        if self.values is not None: nodelist.append(("values", self.values))
        return tuple(nodelist)

class AssignStmt(LocusNode):

    def __init__(self, lvalue=None, rvalue=None):
        self.lvalue = lvalue
        self.rvalue = rvalue

    def __str__(self):
        ret = "AssignStmt:\n\t"
        epilog = ""
        ret += epilog+str(self.lvalue)
        ret += " = "
        ret += epilog+str(self.rvalue)
        return ret

    def __iter__(self):
        if self.lvalue is not None:
            yield self.lvalue
        if self.rvalue is not None:
            yield self.rvalue

    def children(self):
        nodelist = []
        if self.lvalue is not None: nodelist.append(("lvalue", self.lvalue))
        if self.rvalue is not None: nodelist.append(("rvalue", self.rvalue))
        return tuple(nodelist)

class IfStmt(LocusNode):

    def __init__(self, cond=None, true=None, false=None):
        self.cond = cond
        self.trueblock = true
        self.falseblock = false

    def children(self):
        nodelist = []
        if self.cond is not None: nodelist.append(("cond", self.cond))
        if self.trueblock is not None: nodelist.append(("trueblock", self.trueblock))
        if self.falseblock is not None: nodelist.append(("falseblock", self.falseblock))
        return tuple(nodelist)

    def __str__(self):
        ret = "IfStmt:"
        epilog="\n\t"
        prolog=""
        if self.cond is not None:
            ret += epilog+str(self.cond)+prolog
        if self.trueblock is not None:
            ret += epilog+str(self.trueblock)+prolog
        if self.falseblock is not None:
            ret += epilog+str(self.falseblock)+prolog
        return ret

    def __iter__(self):
        if self.cond is not None:
            yield self.cond
        if self.trueblock is not None:
            yield self.trueblock
        if self.falseblock is not None:
            yield self.falseblock

class OrStmt(LocusNode):

    def __init__(self, stmts=None):
        self.stmts = stmts or []

    def __str__(self):
        ret = "OrStmt:"
        for child in self.stmts:
            ret += "\n" + str(child)
        return ret

    def __iter__(self):
        for child in self.stmts:
            yield child

    def __len__(self):
        return len(self.stmts)

    def __getitem__(self, index):
        return self.stmts[index]

    def children(self):
        nodelist = []
        if self.stmts is not None: nodelist.append(("stmts", self.stmts))
        return tuple(nodelist)

class Block(LocusNode):

    def __init__(self, stmts=None):
        self.stmts = stmts or []

    def __str__(self):
        ret = "Block:"
        epilog="\n\t"
        prolog=""
        for child in self:
            ret += epilog+str(child)+prolog
        return ret

    def __iter__(self):
        for child in self.stmts:
            yield child

    def replace(self, old, new):
        oldindex = self.stmts.index(old)
        self.stmts[oldindex] = new

    def children(self):
        nodelist = []
        if self.stmts is not None: nodelist.append(("stmts", self.stmts))
        return tuple(nodelist)

class OrBlock(LocusNode):

    def __init__(self, blocks=None):
        self.blocks = blocks or []

    def __str__(self):
        ret = "OrBlock:"
        epilog="\t"
        prolog=""
        for child in self:
            ret += epilog+str(child)+prolog
        ret += "\nEnd OrBlock"
        return ret

    def __iter__(self):
        for child in (self.blocks):
            yield child

    def __len__(self):
        return len(self.blocks)

    def __getitem__(self, index):
        return self.blocks[index]

    def children(self):
        nodelist = []
        if self.blocks is not None: nodelist.append(("blocks", self.blocks))
        return tuple(nodelist)

class CodeSeqDef(LocusNode):

    def __init__(self, _id=None, bl=None):
        self.id = _id
        self.body = bl

    def __str__(self):
        ret = str(self.id)
        if self.body is not None:
            ret += str(self.body)
        return ret

    def __iter__(self):
        if self.body is not None:
            yield self.body

    def children(self):
        nodelist = []
        if self.id is not None: nodelist.append(("id", self.id))
        if self.body is not None: nodelist.append(("", self.body))
        return tuple(nodelist)

class OptSeqDef(LocusNode):

    def __init__(self, _id=None, bl=None, args=None):
        self.id = _id
        self.args = args
        self.body = bl

    def __str__(self):
        ret = str(self.id)
        if self.args is not None:
            ret += " " + str(self.args) 
        if self.body is not None:
            ret += str(self.body)
        return ret

    def __iter__(self):
        if self.args is not None:
            yield self.args
        if self.body is not None:
            yield self.body

    def children(self):
        nodelist = []
        if self.id is not None: nodelist.append(("id", self.id))
        if self.args is not None: nodelist.append(("args", self.args))
        if self.body is not None: nodelist.append(("body", self.body))
        return tuple(nodelist)

class SearchDef(LocusNode):

    def __init__(self, prebuildcmd=None, measureorig=None, buildcmd=None, runcmd=None):
        self.prebuildcmd = prebuildcmd
        self.measureorig = measureorig
        self.buildcmd = buildcmd
        self.runcmd = runcmd

    def __str__(self):
        return ("prebuildcmd: "+self.prebuildcmd
              + "measureorig: "+self.measureorig 
              + "buildcmd: " + self.measureorig
              + "runcmd: " + self.runcmd)


