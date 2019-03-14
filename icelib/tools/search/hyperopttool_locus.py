'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy, time, math

from hyperopt import fmin, tpe, hp, STATUS_OK, Trials
import hyperopt.pyll.stochastic

from searchtoolinterface import AbstractSearchTool
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall
from icelib.frontend.optlang.locus.nodevisitor import NodeVisitor

argparser = argparse.ArgumentParser(add_help=False)

logice = logging.getLogger(__name__)

class GenericHierarchicalVisitor(NodeVisitor):
    """Generate a dict for search variables. Hierarchical by OR statements. it
    must be traversed in posorder."""

    def __init__(self, astnode=None, hierspace=None):
        self.astnode = astnode
        #self.hiervalues = None
        self.hierspace = hierspace or {}
        self.hierpointer = {} #self.hierspace
        self.orlst = []
    #enddef

    def update(self, node):
        #print type(node),"  updating..."
        #print "Before",self.hierspace,"hierpointer", id(self.hierpointer)
        if type(node) is OrBlock:
            nblks = len(node.blocks)
            newlst = self.orlst #[{} for i in range(nblks)]
            #print "ids of blks",",".join([str(id(x)) for x in newlst])
            self.hierpointer[node.id] = hp.choice(str(node.id), newlst)
            #self.orlst = newlst
        elif type(node) is SearchInteger:
            lcmin = node.rangeexpr.min.value
            lcmax = node.rangeexpr.max.value
            newnode = hp.quniform(str(node.id), lcmin, lcmax, 1)
            self.hierpointer[node.id] = newnode
        elif type(node) is SearchPowerOfTwo:
            lcmin = node.rangeexpr.min.value
            lcmax = node.rangeexpr.max.value
            newnode = hp.choice(str(node.id), [int(math.pow(2,x)) for x in
                    range(int(math.log(lcmin,2)),int(math.log(lcmax,2))+1)])
            self.hierpointer[node.id] = newnode
        #endif
        #print "hierpointer", id(self.hierpointer)
        #for k,v in self.hierpointer.iteritems():
        #    print k,")",v
        #print "==="
    #enddef

    # Do it in pos-order
    def generic_visit(self, node):

        if type(node) is OrBlock:
            oldorlst = self.orlst
            oldpointer = self.hierpointer
            #print "oldpointer", id(oldpointer)
            self.orlst = []
        #endif

        for c in node:
            if type(node) is OrBlock:
                self.hierpointer = {}
                self.orlst.append(self.hierpointer)
                #print "new hierpointer", id(self.hierpointer)

            self.visit(c)
        #endfor

        if type(node) is OrBlock:
            self.hierpointer = oldpointer
            #print "hierspace restablished",id(self.hierpointer)
        #endif

        if isinstance(node, self.astnode):
            self.update(node)
        #endif

        if type(node) is OrBlock:
            self.orlst = oldorlst
        #endif
    #enddef
#endclass

class HyperOptTool(AbstractSearchTool):
    """Hyperopt driver to search the optimization space. """

    TIME_CHK = 'checkcmd'
    TIME_RUN = 'runcmd'
    TIME_BLD = 'buildcmd'
    TIME_GEN = 'gencode'
    TIME_SRCH = 'search'

    def __init__(self, iceargs):
        self.iceargs = iceargs
        self.space = None

        self.timing = {HyperOptTool.TIME_GEN:[], 
                        HyperOptTool.TIME_CHK:[], 
                        HyperOptTool.TIME_RUN:[], 
                        HyperOptTool.TIME_BLD:[], 
                        HyperOptTool.TIME_SRCH:[]}
    #enddef

    def _buildSearchNodes(self, ent):
        senodes = OrBlock, OptionalStmt, OrStmt,\
                SearchEnum, SearchPerm, SearchPowerOfTwo
        visitor = GenericHierarchicalVisitor(senodes)
        visitor.visit(ent)

        #print visitor.hierpointer
        #for k,v in visitor.hierpointer.iteritems():
        #    print k,v.pprint(sys.stdout)
        #print hyperopt.pyll.stochastic.sample(visitor.hierpointer)

        return visitor.hierpointer
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        logice.debug("start")
        print inpoptuni
        self.optuni = copy.deepcopy(inpoptuni)

        # traverse the space conditionally
        self.space = {}
        for name, ent in self.optuni.iteritems():
            logice.info("name: %s",name)
            self.space[name] = self._buildSearchNodes(ent)
        #endfor
        logice.info('Space generated {}'.format(self.space))

        #TODO print out the space size.
        return True
    #enddef

    def search(self, origmetric=None):
        #return None
        srch_start = time.time()

        trials = Trials()
        best = fmin(self.objective,
                self.space,
                algo=tpe.suggest,
                max_evals=self.iceargs.ntests,
                trials=trials)

        srch_end = time.time()

        self.timing[HyperOptTool.TIME_SRCH].append(srch_end - srch_start)
    #enddef

    def objective(self, inp):
        logice.info("start")
        #compile

        #run

        logice.info("end")
        #return metric 

    #enddef




