'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:
import itertools, logging

import icelib.frontend.optlang.locus.locusast as modlocusast

log = logging.getLogger("LocusVisitor")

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

class GenericVisitor(NodeVisitor):

    def __init__(self, astnode=None):
        self.values = []
        self.parent = None
        self.astnode = astnode

    def generic_visit(self, node):
#        print "generic_visit", type(node)
        if isinstance(node, self.astnode):
#            print type(self.parent), type(node)
            self.values.append((self.parent, node))

        oldparent = self.parent
        self.parent = node
        for c in node:
            self.visit(c)
        self.parent = oldparent
#        print node

class OrStmtVisitor(NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OrStmt(self, node):
#        print "visit_OrBlock", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node

class OrStmtAndParentVisitor(NodeVisitor):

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

class OptionalStmtVisitor(NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OptionalStmt(self, node):
        #print "visit_OptionalStmt", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node

class OrBlockVisitor(NodeVisitor):

    def __init__(self):
        self.values = []

    def visit_OrBlock(self, node):
#        print "visit_OrBlock", type(node)
        self.values.append(node)

        for c in node:
            self.visit(c)
#        print node
#endclass OrBlockVisitor

