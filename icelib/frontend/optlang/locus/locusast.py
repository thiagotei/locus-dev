'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

class LocusAST(object):

#    def __init__(self, codeseq={}, optseq={}, _vars={}, searchdef=None):
#        self.codeseq = codeseq
#        self.optseq = optseq
#        self.vars = _vars
    def __init__(self, symtable=None, searchdef=None):
        print "Creating LocusAST", symtable
        self.symtable = symtable or {}
        self.searchdef = searchdef

    def __iter__(self):
        return self.symtable.iteritems()

#def compareLocusASTs(ast1, ast2):
    
#    compare all childre by each node. Needs to implement __eq__ in all nodes
#    for c in izip(ast1.children())


#end compareLocusASTs

class LocusNode(object):

    def __init__(self):
        pass

    def children(self):
        """ A sequence of all children that are Nodes
        """
        pass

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
        for c in node:
            self.visit(c)

#endclass NodeVisitor

class MainDef(LocusNode):

    def __init__(self):
        raise NotImplementedError()

#class AddExpr(LocusNode):
#
#    def __init__(self, opA=None, opB=None):
#        self.opA = opA
#        self.opB = opB

#    def __str__(self):
#        ret = "Empty"
#        if self.opA and self.opB:
#            ret += str(self.opA) + " + " + str(self.opB)
#        return ret

class RangeExpr(LocusNode):

    def __init__(self, _min=None, _max=None, step=1):
        self.min = _min
        self.max = _max
        self.step = step

    def __str__(self):
        return str(self.min)+".."+str(self.max)+".."+str(self.step)

class Argument(LocusNode):

    def __init__(self, name=None, value=None):
        self.name = name
        self.value = value

    def __str__(self):
        if self.name:
            ret = str(self.name)+"="+str(self.value)
        else:
            ret = str(self.value)
        return ret

    def __iter__(self):
        if self.name is not None:
            yield self.name
        if self.value is not None:
            yield self.value

class Return(LocusNode):

    def __init__(self, exprs=None):
        self.exprs = exprs or []

    def __str__(self):
        ret = "return " + ", ".join(map(str, self.exprs))
        return ret

    def __iter__(self):
        for child in self.exprs:
            yield child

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

class FuncCall(LocusNode):

    def __init__(self, name=None, arglist=None):
        self.name = name
        self.arglist = arglist

    def __str__(self):
        ret = str(self.name)
        if self.arglist is not None:
            ret += " ("+", ".join(map(str,self.arglist))+")"
        else:
            ret += " ()"
        return ret

    def children(self):
        nodelist = []
        if self.name is not None: nodelist.append(("name", self.name))
        if self.arglist is not None: nodelist.append(("arglist", self.arglist))
        return tuple(nodelist)

    def __iter__(self):
        if self.name is not None:
            yield self.name
        if self.arglist is not None:
            yield self.arglist

#class Expr(LocusNode):
#
#    def __init__(self, expr=None):
#        self.expr = expr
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

#class Stmt(LocusNode):
#
#    def __init__(self):
#        self.exprs = None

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

class Block(LocusNode):

    def __init__(self, stmts=None):
        self.stmts = stmts or []

    def __str__(self):
        ret = ""
        epilog="\n\t"
        prolog=""
        for child in self.stmts:
            ret += epilog+str(child)+prolog
        return ret

    def __iter__(self):
        for child in self.stmts:
            yield child

class OrBlock(LocusNode):

    def __init__(self, blocks=None):
        self.blocks = blocks or []

    def __str__(self):
        ret = ""
        epilog="\n\t"
        prolog=""
        for child in self.blocks:
            ret += epilog+str(child)+prolog
        return ret

    def __iter__(self):
        for child in (self.blocks):
            yield child

class CodeSeqDef(LocusNode):

    def __init__(self, name=None, bl=None):
        self.name = name
        self.body = bl

    def __str__(self):
        ret = str(self.name)
        if self.body is not None:
            ret += str(self.body)
        return ret

    def __iter__(self):
        if self.body is not None:
            yield self.body

class OptSeqDef(LocusNode):

    def __init__(self, name=None, bl=None, args=None):
        self.name = name
        self.args = args
        self.body = bl

    def __str__(self):
        ret = str(self.name)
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


