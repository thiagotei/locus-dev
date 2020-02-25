'''

@author: thiago
'''
import logging, sys

from .locusast import Block, IfStmt, AssignStmt, PrintStmt,\
        OrBlock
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
        #cls.fixEmptyFalsePtr(vis.root, exitnode)

        return vis.root
    ##

    @classmethod
    def cfg2ast(cls, entry):
        """ Convert back the cfg to the ast format.
            Receives a reference to the entry node.
        """
        # traverse for each reg nod create a block
        # for each if create an IfStmt
        # for each or block an OrBlock
        pass
        cls.traverse(entry,)
    ##

    @classmethod
    def predecessors(cls, entry):
        """ Receive a cfg entry node an return a dictionary of 
            (a list of) predecessors per node.
        """
        pred = {}
        def getpred(node):
            if node.true is not None:
                idx = node.true.unqid
                if idx not in pred:
                    pred[idx] = []
                pred[idx].append(node)

            if node.false is not None:
                idx = node.false.unqid
                if idx not in pred:
                    pred[idx] = []
                pred[idx].append(node)
        ##

        cls.traverse(entry, getpred)
        return pred
    ##

    @classmethod
    def getdefs(cls, entry):
        """Return dict of definitions per variable of the whole
           program.
        """
        alldefs = {}

        def findassigns(node):
            for inst in node.stmts:
                if isinstance(inst, AssignStmt):
                    varname = inst.lvalue.name
                    if varname not in alldefs:
                        #alldefs[varname] = []
                        alldefs[varname] = {}
                    #
                    #alldefs[varname].append(inst)
                    alldefs[varname][inst.unqid] = inst
                    #
                #
            #
        ##

        cls.traverse(entry, findassigns)

        return alldefs
    ##

    @classmethod
    def dictfycfg(cls, root):
        """ Receive a cfg entry node and return a dict of of cfg bbs.
        """
        bbdict = {}

        def dictfy(node):
            if node.unqid not in bbdict:
                bbdict[node.unqid] = node
        ##
        cls.traverse(root, dictfy)
        return bbdict
    ###

    @classmethod
    def listfycfg(cls, root):
        """ Receive a cfg entry node and return a list of of cfg bbs.
        """
        bbdict = cls.dictfycfg(root)

        bblist = [v for k,v in sorted(bbdict.items())]
        return bblist
    ###

    @classmethod
    def write(cls, root, buf=sys.stdout):
        def writeFunc(node):
            buf.write(str(node))

        LocusCFG.traverse(root, writeFunc)
    #enddef

    @classmethod
    def traverse(cls, root, func):
        visited = {} 
        visit = [root]
        while visit:
            node = visit[0]
            del visit[0]
            if node.unqid not in visited:
                #print("type(node)", node.unqid, type(node), node)
                visited[node.unqid] = True
                #if node.true is not None:
                #    visit.append(node.true)
                #if node.false is not None:
                #    visit.append(node.false)
                for e, desc in node.edges:
                    visit.append(e)
                func(node)
            #endif
        #endwhile
    #enddef

    @classmethod
    def fixEmptyFalsePtr(cls, root, exit):
        """ifs without an else in some cases end without
           the false pointer set. This set them to the exit node.
        """
        def chgCond(node):
            #if node.iscond() and node.false is None:
            if node.iscond(): # and node.false is None:
                foundfalse = False
                for e, desc in node.edges:
                    if desc == "false":
                        foundfalse = True
                        break
                    #
                ##
                if not foundfalse:
                    node.edges.add((exit,""))
                #
            #
        ##
        cls.traverse(root, chgCond)
    #enddef

    @classmethod
    def drawcfg(cls, root, title="LocusCFG"):
        from pydot import Dot, Edge, Node
        g = Dot(graph_type='digraph', label=title, labelloc='t')
        g.set_node_defaults(shape="box", nojustify="true")
        dictnodes = {}

        def inst2str(node, mlinejust="\l"):
            ret = ""
            if node.isentry() or node.isexit():
                return CFGBB.strType(node.type)
            elif node.isorblk():
                return str(node.unqid)+") "+CFGBB.strType(node.type)
            #

            ret += str(node.unqid)+") "

            for i in node.stmts:
                if node.iscond():
                    ret += str(i.unqid)+". if "+str(i)
                else:
                    ret += str(i.unqid)+". "+str(i)+";"
                #
                ret += mlinejust
                #break
            ##
            return ret
        ###

        def genedge(node):
            #if node.isentry():
            # Nodes
            if node.unqid not in dictnodes:
                nodeid = str(node.unqid)
                nodestr = inst2str(node) 
                dictnodes[node.unqid] = nodeid  #Node(shape='box')
                g.add_node(Node(nodeid, label=nodestr))

            for e, desc in node.edges:
                if e.unqid not in dictnodes:
                    nodeid = str(e.unqid)
                    nodestr = inst2str(e)
                    dictnodes[e.unqid] = nodeid
                    g.add_node(Node(nodeid, label=nodestr))

            #Edges
            if node.iscond():
                for e, desc in node.edges:
                    if desc == 'true':
                        color = 'green'
                    elif desc == 'false':
                        color = 'red'
                    else:
                        color = 'pink'

                    g.add_edge(Edge(dictnodes[node.unqid],
                        dictnodes[e.unqid],
                        color=color))
            else:
                for e, desc in node.edges:
                    g.add_edge(Edge(dictnodes[node.unqid],
                        dictnodes[e.unqid],
                        color='blue'))
                    #print(node.unqid,"->",node.true.unqid)
            #endif

        cls.traverse(root, genedge)
        #print("dictnodes: ", dictnodes)

        g.write_png(title.replace(' ','_')+'.png')
        #g.write_dot('opa.dot')
    #enddef

class CFGBB():
    """Represents a basic block on cfg"""
    ENTRY = 0
    EXIT  = 1
    REG = 2
    COND = 3
    ORBLK = 4
    __id = 0
    def __init__(self, 
                edges=None,
                stmts=None,
                _type=REG):
        self.unqid = CFGBB.__id
        CFGBB.__id += 1
        #self.true = true
        #self.false = false
        self.edges = edges or set()
        self.stmts = stmts or []
        self.type = _type
    #enddef

    def iscond(self):
        return self.type == self.COND

    def isentry(self):
        return self.type == self.ENTRY

    def isexit(self):
        return self.type == self.EXIT

    def isorblk(self):
        return self.type == self.ORBLK

    @staticmethod
    def resetid():
        CFGBB.__id = 0

    @classmethod
    def strType(cls, ty):
        if ty == cls.REG:
            return "Reg"
        elif ty == cls.COND:
            return "Cond"
        elif ty == cls.ENTRY:
            return "Entry"
        elif ty == cls.EXIT:
            return "Exit"
        elif ty == cls.ORBLK:
            return "OrBlk"
        else:
            return "Unknown"

    def __str__(self):
        ret = "Node "+self.strType(self.type)+" "+str(self.unqid)+":\n"
        for i in self.stmts:
            ret += "  stmt "+str(i.unqid)+": "+str(i)+"\n"

        for e, desc in self.edges:
            ret += "  "+desc+": "+str(e.unqid)+"\n"

        #if self.true is not None:
        #    ret += "  true: "+str(self.true.unqid)+"\n"
        #if self.false is not None:
        #    ret += "  false: "+str(self.false.unqid)+"\n"
        return ret
    ###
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
        CFGBB.resetid()
        self.root = CFGBB(_type=CFGBB.ENTRY) 
        self.parbb = self.root #par
        self.inedges = set([(self.root,"true")])
        #self.inedges = set() #set([(self.root,"true")])
        self.outedges = set()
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
                if isinstance(c, (IfStmt, OrBlock)):
                    print(self.spaces*" ","Block/IfStmt before")
                    #self.inedges = set([(self.parbb,'true')])
                    #self.inedges.add((self.parbb,'true'))
                    afterif = True

                    #save the outedges
                    oldoutedges = self.outedges
                    self.outedges = set()

                elif first or afterif:
                    print(self.spaces*" ","Block/ first ", first, " afterif ",afterif )
                    newnd = CFGBB()

                    #print(self.spaces*" ","Block/ indges [", "; ".join([str(i.unqid)+", "+x for
                    #    i,x in self.inedges]),"] -> ",newnd.unqid )

                    Ast2CfgVisitor.setInedgesTgt(self.inedges, newnd)

                    self.indedges = set()
                    #self.inedges = set([(self.parbb,'true')])
                    self.parbb = newnd
                    first = False
                    afterif = False
                ##

                self.visit(c)

                if isinstance(c, (IfStmt, OrBlock)):
                    # make the outedges -> indedges
                    self.inedges = self.outedges
                    log.debug(self.spaces*"="+" if ifstmt orblk inedges "+
                            self.stredges(self.inedges))
                    #restore outedges
                    self.outedges = oldoutedges
                    log.debug(self.spaces*" "+ " if ifstmt orblk outedges "+
                            self.stredges(self.outedges))
                #
            #endfor

            self.outedges.add((self.parbb, "true"))
            print(self.spaces*" ","Block/ outedges ",
                    self.stredges(self.outedges))

        elif isinstance(node, IfStmt):
            first = False

            for cond, blk in node.ifblks:
                newcondnd = CFGBB(_type=CFGBB.COND)
                newcondnd.stmts = [cond]
                #print(self.spaces*" ","IfStmt/ newcond ", newcondnd.unqid, " ", str(cond))

                Ast2CfgVisitor.setInedgesTgt(self.inedges, newcondnd)

                self.inedges = set([(newcondnd,"true")])

                #print("IfStmt/ outedges A [", "; ".join([str(i.unqid)+", "+x for
                #    i,x in self.inedges]),"]" )

                self.visit(blk)

                # save the inedges
                self.inedges = set([(newcondnd,"false")])
            #endfor

            # if there is an else block the
            # the edge of the last cond false goes to else.
            if node.elseblk is not None:
                #print(self.spaces*" ","IfStmt/ else ")

                #Ast2CfgVisitor.setInedgesTgt(self.inedges, node.elseblk)

                self.visit(node.elseblk)

                # reset inedges because it was already used on node visit
                self.inedges = set()
            #endif

            self.outedges.update(self.inedges)
            print(self.spaces*" ","IfStmt/ outedges  [", "; ".join([str(i.unqid)+", "+x for
                    i,x in self.outedges]),"]" )

        elif isinstance(node, OrBlock):
            newBB = CFGBB(_type=CFGBB.ORBLK)
            Ast2CfgVisitor.setInedgesTgt(self.inedges, newBB)
            newedge = (newBB,'orblkpar')

            print(self.spaces*" ","OrBlock:")
            for blk in node:
                self.inedges = set([newedge])
                print(self.spaces*" ","Children:")
                self.visit(blk)
                self.outedges.update(self.inedges)
            ##

            if newedge in self.outedges:
                self.outedges.remove(newedge)
            #
        elif isinstance(node, (AssignStmt, PrintStmt)):
            self.parbb.stmts.append(node)
            #print(self.spaces*" ","stmt: ", node)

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
        #print(inedges, type(inedges))
        for obj, nam in inedges:
            obj.edges.add((tgt, nam))
            #if nam == "true":
            #    obj.true = tgt
            #else:
            #    obj.false = tgt
            #
        ##
    #enddef

    @staticmethod
    def stredges(edges):
        return "["+"; ".join([str(i.unqid)+", "+x for
                    i,x in edges])+"]"
    ###

#endclass
