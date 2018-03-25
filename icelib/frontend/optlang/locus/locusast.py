'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

class LocusAST(object):
    
    def __init__(self):
        self.codeseq = {}
        self.optseq = {}
        self.vars = {}

class LocusNode(object):

    def __init__(self):
        pass

class MainDef(LocusNode):

    def __init__(self):
        raise NotImplementedError()

class AddExpr(LocusNode):

    def __init__(self, opA=None, opB=None):
        self.opA = opA
        self.opB = opB

    def __str__(self):
        ret = "Empty"
        if self.opA and self.opB:
            ret += str(self.opA) + " + " + str(self.opB)
        return ret

class AssignStmt(LocusNode):

    def __init__(self, var=None, expr=None):
        self.var = var
        self.expr = expr

class Stmt(LocusNode):

    def __init__(self):
        self.exprs = None

class IfStmt(LocusNode):

    def __init__(self, cond=None, true=None, false=None):
        self.cond = cond
        self.trueblock = true
        self.falseblock = false

class OrStmt(LocusNode):

    def __init__(self, stmts=[]):
        self.stmts = stmts

class Block(LocusNode):

    def __init__(self, stmts=[]):
        self.stmts = stmts

class OrBlock(LocusNode):

    def __init__(self, blocks=[]):
        self.blocks = blocks

class CodeSeqDef(LocusNode):

    def __init__(self, name="Empty", bl=None):
        self.name = name
        self.block = bl

class OptSeqDef(LocusNode):

    def __init__(self, name="Empty", bl=None):
        self.name = name
        self.block = bl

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


