'''

@author: thiago
'''
import logging

from .locusast import Block, IfStmt, AssignStmt, PrintStmt
from .nodevisitor import NodeVisitor
#from .locusvisitor import GenericVisitor

log = logging.getLogger("LocusCFG")

class LocusCFG():

    def __init__(self):
        #self.cfgroot = None
        pass

    @classmethod
    def ast2cfg(cls, inp):
        """Assuming receive a block of code."""
        vis = Ast2CfgVisitor()
        vis.visit(inp)
        exitnode = CFGBB(_type=CFGBB.EXIT)

        Ast2CfgVisitor.setInedgesTgt(vis.outedges, exitnode)

        # fix the ifs that do not receive the else arrow
        cls.fixEmptyFalsePtr(vis.root, exitnode)

        return vis.root

    @classmethod
    def print(cls, root):
        def printFunc(node):
            print("Node ",CFGBB.strType(node.type)," ",node.unqid,":")
            for i in node.instrs:
                print("  inst: ", str(i))
            if node.true is not None:
                print("  True: ",node.true.unqid)
            if node.false is not None:
                print("  False: ", node.false.unqid)

        LocusCFG.traverse(root, printFunc)
    #enddef

    @classmethod
    def traverse(cls, root, func):
        visited = {} 
        visit = [root]
        while visit:
            node = visit[0]
            del visit[0]
            if node.unqid not in visited:
                visited[node.unqid] = True
                if node.true is not None:
                    visit.append(node.true)
                if node.false is not None:
                    visit.append(node.false)
                func(node)
            #endif
        #endwhile
    #enddef

    @classmethod
    def fixEmptyFalsePtr(cls, root, exit):
        """Loops without an else in some cases end without
           the false pointer set. This set them to the exit node.
        """
        def chgCond(node):
            if node.type == CFGBB.COND:
                node.false = exit

        cls.traverse(root, chgCond)
    #enddef

    @classmethod
    def drawcfg(cls, root):
        from pydot import Dot, Edge
        title = "Locus CFG"
        g = Dot(graph_type='digraph', label=title, labelloc='t')

        def genedge(node):
            if node.true is not None:
                g.add_edge(Edge(str(node.unqid), str(node.true.unqid)))
            if node.false is not None:
                g.add_edge(Edge(str(node.unqid), str(node.false.unqid)))

        cls.traverse(root, genedge)

        g.write_png('opa.png')
    #enddef

class CFGBB():
    """Represents a basic block on cfg"""
    ENTRY = 0
    EXIT  = 1
    REG = 2
    COND = 3
    __id = 0
    def __init__(self, true=None,
                        false=None,
                        instrs=None,
                        _type=REG):
        self.unqid = CFGBB.__id
        CFGBB.__id += 1
        self.true = true
        self.false = false
        self.instrs = instrs or []
        self.type = _type
    #enddef

    @staticmethod
    def strType(ty):
        if ty == CFGBB.REG:
            return "Reg"
        elif ty == CFGBB.COND:
            return "Cond"
        elif ty == CFGBB.ENTRY:
            return "Entry"
        elif ty == CFGBB.EXIT:
            return "Exit"
        else:
            return "Unknown"

#endclass

#class CFGOrBB(CFGBB):

#    def __init__(self, bbs=[]):
#        self,

# Ast2CfgVisitor 
class Ast2CfgVisitor(NodeVisitor):

    #def __init__(self, astnode=None, par=None):
    def __init__(self, par=None):
        #self.values = []
#        self.parent = par
#        self.astnode = [Block, IfStmt] #leadnodes
        self.root = CFGBB(_type=CFGBB.ENTRY) 
        self.parbb = self.root #par
        self.inedges = [(self.root,"true")] 
        self.outedges = []
        self.spaces = -2
        #self.root.true = self.parbb

    def generic_visit(self, node):
        self.spaces +=2

        if isinstance(node, Block):
            #for edg in self.inedges:
            #    edg = self.parbb
            #
            first = True
            afterif = False
            for i, c in enumerate(node):
                print(self.spaces*" ","Block/ Children: ", i)
                if isinstance(c, IfStmt):
                    print(self.spaces*" ","Block/IfStmt before")
                    self.inedges = [(self.parbb,'true')]
                    afterif = True

                    #save the outedges
                    oldoutedges = self.outedges
                    self.outedges = []

                elif first or afterif:
                    print(self.spaces*" ","Block/ first ", first, " afterif ",afterif )
                    newnd = CFGBB()

                    print(self.spaces*" ","Block/ indges [", "; ".join([str(i.unqid)+", "+x for
                        i,x in self.inedges]),"]" )

                    Ast2CfgVisitor.setInedgesTgt(self.inedges, newnd)

                    self.indedges = []
                    self.parbb = newnd
                    first = False
                    afterif = False
                ##

                self.visit(c)

                if isinstance(c, IfStmt):
                    # make the outedges -> indedges
                    self.inedges = self.outedges
                    #restore outedges
                    self.outedges = oldoutedges
                #
            #endfor

            self.outedges += [(self.parbb, "true")]
            print(self.spaces*" ","Block/ outedges  [", "; ".join([str(i.unqid)+", "+x for
                    i,x in self.outedges]),"]" )

        elif isinstance(node, IfStmt):
            first = False

            for cond, blk in node.ifblks:
                newcondnd = CFGBB(_type=CFGBB.COND)
                newcondnd.instrs = [cond]
                print(self.spaces*" ","IfStmt/ newcond ", newcondnd.unqid, " ", str(cond))
                #newblknd = CFGBB()

                Ast2CfgVisitor.setInedgesTgt(self.inedges, newcondnd)

                self.inedges = [(newcondnd,"true")]

                #print("IfStmt/ outedges A [", "; ".join([str(i.unqid)+", "+x for
                #    i,x in self.inedges]),"]" )

#                oldparbb = self.parbb
#                self.parbb = 
                self.visit(blk)
#                self.parbb = oldparbb

                # save the inedges
                #self.outedges += self.inedges
                self.inedges = [(newcondnd,"false")]
            #endfor

            # if there is an else block the
            # the edge of the last cond false goes to else.
            if node.elseblk is not None:
                print(self.spaces*" ","IfStmt/ else ")

                Ast2CfgVisitor.setInedgesTgt(self.inedges, node.elseblk)

                self.visit(node.elseblk)

                # reset inedges because it was already used on node visit
                self.inedges = []
            #endif
            self.outedges += self.inedges
            print(self.spaces*" ","IfStmt/ outedges  [", "; ".join([str(i.unqid)+", "+x for
                    i,x in self.outedges]),"]" )

        elif isinstance(node, (AssignStmt, PrintStmt)):
            self.parbb.instrs.append(node)

        else:
            log.warning("Found a type {} not coverted".format(type(node)))
            return
            #for c in node:
            #    self.visit(c)
        #endif
        self.spaces -=2
    #enddef

    @staticmethod
    def setInedgesTgt(inedges, tgt):
         for obj, nam in inedges:
            if nam == "true":
                obj.true = tgt
            else:
                obj.false = tgt
            #
        ##
    #enddef

#endclass
