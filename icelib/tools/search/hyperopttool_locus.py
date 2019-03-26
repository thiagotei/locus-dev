'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy, time, math

from hyperopt import fmin, tpe, hp, STATUS_OK, STATUS_FAIL, Trials
import hyperopt.pyll.stochastic

from searchtoolinterface import AbstractSearchTool
from icelib.util.exceptions import OptimizationError
from icelib.util.cmds import Commands
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall, Block
from icelib.frontend.optlang.locus.nodevisitor import NodeVisitor
from icelib.backend.interpreter import topblkinterpreter
from icelib.backend.codegen import CodeGen
#from icelib.tools.search.opentunertool_locus import OpenTunerTool

import icelib.tools.search.searchbase as searchbase
import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)

logice = logging.getLogger(__name__)

class GenericHierarchicalVisitor(NodeVisitor):
    """Generate a dict for search variables. Hierarchical by OR statements. it
    must be traversed in posorder."""

    OR_IDX_STR = "or_blk_idx"

    def __init__(self, astnode=None):
        self.astnode = astnode
        self.hierpointer = {} # output, hierarquical representation of the space
        self.orlst = []
        self.searchnodes = [] # output, info about each search node
        self.parent = None
        self.parentscope = None
        self.spacesizetmp = 1 # ouput, size of hierarquical space
    #enddef

    def update(self, node):
        #print type(node),"  updating..."
        #print "Before",self.hierspace,"hierpointer", id(self.hierpointer)
        newnode = None
        dimlen = 1
        if type(node) is OrBlock:
            nblks = len(node.blocks)
            newlst = self.orlst #[{} for i in range(nblks)]
            #print "ids of blks",",".join([str(id(x)) for x in newlst])
            newnode = hp.choice(str(node.id), newlst)
        elif type(node) is SearchInteger:
            lcmin = node.rangeexpr.min.value
            lcmax = node.rangeexpr.max.value
            newnode = hp.quniform(str(node.id), lcmin, lcmax, 1)
            dimlen = lcmax - lcmin + 1
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        elif type(node) is SearchPowerOfTwo:
            lcmin = node.rangeexpr.min.value
            lcmax = node.rangeexpr.max.value
            choicelst = [int(math.pow(2,x)) for x in
                    range(int(math.log(lcmin,2)),int(math.log(lcmax,2))+1)]
            newnode = hp.choice(str(node.id), choicelst)
            dimlen = len(choicelst)
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        elif type(node) is SearchEnum:
            dimlen = len(node.values)
            newnode = hp.choice(str(node.id), range(dimlen))
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        else:
            raise NotImplementedError("Not implemented for this "
                    "type:"+str(type(node)))
        #endif
        self.hierpointer[node.id] = newnode
        #print "hierpointer", id(self.hierpointer)
        #for k,v in self.hierpointer.iteritems():
        #    print k,")",v
        #print "==="
    #enddef

    # Do it in pos-order
    def generic_visit(self, node):
        #print "B gen_vis", node.id," : ", type(node), self.spacesize,self.spacesizetmp #" = "#, node

        if hasattr(node, 'scope'):
            self.parentscope = node.scope

        if isinstance(node, self.astnode):
            self.searchnodes.append((self.parent, node, self.parentscope))

        if type(node) is OrBlock:
            oldorlst = self.orlst
            oldpointer = self.hierpointer
            #print "oldpointer", id(oldpointer)
            self.orlst = []
        #endif

        if type(node) is OrBlock or \
            type(node) is Block:
            childspacesize = []
            #oldspacesizetmp = self.spacesizetmp
            self.spacesizetmp = 1
        #endif

        oldparent = self.parent
        oldparentscope = self.parentscope
        self.parent = node
        ind = 0
        for c in node:
            if type(node) is OrBlock:
                self.hierpointer = {}
                # track the index of each block in the orblk
                self.hierpointer[self.OR_IDX_STR] = ind
                self.orlst.append(self.hierpointer)
                #print "new hierpointer", id(self.hierpointer)
            #endif

            self.visit(c)
            if type(node) is OrBlock or \
                type(node) is Block:
                childspacesize.append(self.spacesizetmp)
                self.spacesizetmp = 1
            #endif

            ind += 1
        #endfor

        self.parent = oldparent
        self.parentscope = oldparentscope


        if type(node) is OrBlock:
            self.hierpointer = oldpointer
            #print "hierspace restablished",id(self.hierpointer)
        #endif

        if isinstance(node, self.astnode):
            self.update(node)
        #endif

        if type(node) is OrBlock:
            # in hierarchical spaces it is a sum
            total = 0
            for v in childspacesize:
                #print "OR child",v
                total += v
            self.spacesizetmp = total
            #print "OR update spacesize", self.spacesizetmp
        elif type(node) is Block:
            total = 1
            for v in childspacesize:
                total *= v
            self.spacesizetmp = total
            #print "Block update", self.spacesizetmp
        #endif

        if type(node) is OrBlock:
            self.orlst = oldorlst
        #endif
        #print "END B gen_vis", node.id," : ", type(node), self.spacesize,self.spacesizetmp #" = "#, node
    #enddef
#endclass

class HyperOptTool(AbstractSearchTool):
    """Hyperopt driver to search the optimization space. """

    TOP_BLK_STR = '_topblk_'

    def __init__(self, iceargs):
        self.iceargs = iceargs
        self.space = None
        self.cfgsexecuted = 0

        self.timing = {searchbase.TIME_GEN:[], 
                        searchbase.TIME_CHK:[], 
                        searchbase.TIME_RUN:[], 
                        searchbase.TIME_BLD:[], 
                        searchbase.TIME_SRCH:[]}
    #enddef

    def _buildSearchNodes(self, ent):
        #print ent
        #print "==="
        senodes = OrBlock, OptionalStmt, OrStmt,\
                SearchEnum, SearchPerm, SearchPowerOfTwo
        visitor = GenericHierarchicalVisitor(senodes)
        visitor.visit(ent)

        spacesize = visitor.spacesizetmp
        #print "Final space size", spacesize
        dictid = {n.id:(p,n,s) for p,n,s in visitor.searchnodes}
        #print visitor.hierpointer
        #for k,v in visitor.hierpointer.iteritems():
        #    print str(k)+": ",v.pprint(sys.stdout)
        #print hyperopt.pyll.stochastic.sample(visitor.hierpointer)

        return visitor.hierpointer, dictid, spacesize
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        logice.debug("start")
        self.optuni = copy.deepcopy(inpoptuni)
        self.parsedsrcfiles = parsedsrcfiles
        self.orighashes = orighashes

        # Hierarchical representation of the sapce. traverse the space
        # conditionally.
        self.space = {}

        # Search node dict has information of parent, scope for each search node.
        self.searchnodes = {}

        # Revert search dict saves how to revert the search nodes to the
        # original state.
        self.revertsearch = {}

        # Global scope added to the search space.
        logice.debug("Starting name: {}".format(self.TOP_BLK_STR))
        self.space[self.TOP_BLK_STR], dictid, spacesize  = self._buildSearchNodes(self.optuni.topblk)
        self.searchnodes.update(dictid)
        logice.info("Done name: {} space size: {}".format(self.TOP_BLK_STR,spacesize))

        # Add each CodeReg to the search space.
        for name, ent in self.optuni.iteritems():
            logice.debug("Starting name: {}".format(name))
            self.space[name], dictid, spacesize = self._buildSearchNodes(ent)
            self.searchnodes.update(dictid)
            logice.info("Done name: {} space size: {}".format(name, spacesize))
        #endfor
        logice.info('Space generated {}'.format(self.space))

        #print "Complet space", self.space
        #TODO print out the space size.
        return True
    #enddef

    def search(self, origmetric=None):
        #return None
        self.origmetric = origmetric

        # prebuild. ATTENTION: No search variables allowed on prebuild, since it
        # happens before the search starts.
        searchobj = self.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        bld_res = searchbase.searchCmd(prebuildcmd,
                             self.iceargs.output,
                             Commands.callCmdDic,
                             "Pre-Building")

        srch_start = time.time()

        trials = Trials()
        best = fmin(self.objective,
                self.space,
                algo=tpe.suggest,
                max_evals=self.iceargs.ntests,
                trials=trials)

        srch_end = time.time()

        self.timing[searchbase.TIME_SRCH].append(srch_end - srch_start)

        # Converts the final best result into self.optuni to be used later.
        # For instance, on saving the best_<something>.locus file.
        self.finalresult = None
    #enddef

    def _createcfgint(self, inp):
        cfgint = {}
        def visit(dic, cfgint):
            for k,v in dic.iteritems():
                #if isinstance(k, int) and isinstance(v, dict):
                #logice.info("{}: {}".format(k,v))
                if isinstance(v, dict):
                    if isinstance(k, int):
                        cfgint[k] = v[GenericHierarchicalVisitor.OR_IDX_STR]
                    #endif
                    visit(v, cfgint)
                elif isinstance(k, int):
                    cfgint[k] = v
                #endif
            #endfor
        #enddef
        visit(inp, cfgint)
        return cfgint
    #enddef

    def objective(self, inp):
        logice.info("start")

        print "Objective eita!", inp
        cfgint = self._createcfgint(inp)
        print "cfgint",cfgint
        #print "searchnodes",len(self.searchnodes), self.searchnodes

        # Create and prune a temporary search nodes 
        searchnodes_obj = {j: self.searchnodes[j] for j in cfgint if j in self.searchnodes}

        #print "Current searchnodes",len(searchnodes_obj), searchnodes_obj

        # check bounds
        logice.info("@@@ cfg_id: {} -> {}".format(self.cfgsexecuted,
            searchbase.prettyprintcfg(searchnodes_obj, cfgint)))

        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(searchnodes_obj, cfgint)
        except Exception as e:
            # Code generation failed, go to next!
            #logice.exception(e)
            logice.warn(e)
            # Fixed What to return when experiment fail?
            return {'status': STATUS_FAIL}
        #end except

        searchobj = self.optuni.search

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            searchbase.convertDesiredResult(searchnodes_obj, cfgint,
                    self.revertsearch)

            ###
            # Evaluate the global scope.
            # before interpreting global scope need to add the global scope
            # search variables need to be added to global scope.
            topblkinterpreter(self.optuni.topblk)

            ###
            # Evaluate the search def block statements that may depend on the
            # global scope.
            localbuildcmd = searchobj.execute(searchobj.buildcmd)
            localruncmd = searchobj.execute(searchobj.runcmd)
            localcheckcmd = searchobj.execute(searchobj.checkcmd)
            #endfor

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))
            gencode_start = time.time()
            undoList = CodeGen.genCode(self.parsedsrcfiles, self.orighashes, 
                    self.optuni, self.iceargs, self.cfgsexecuted)
            gencode_end = time.time()

            self.timing[searchbase.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            return {'status': STATUS_FAIL}

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to when experiment fail?
            return {'status': STATUS_FAIL}

        finally:
            searchbase.revert2origsearchnodes(searchnodes_obj,
                    self.revertsearch)
            logice.debug("Returned the optuni to original state.")
        #end try

        #build, compile
        bld_start = time.time()
        bld_res = searchbase.searchCmd(localbuildcmd,
                             self.iceargs.output,
                             Commands.callCmdDic,
                             "Building")

        bld_end= time.time()
        self.timing[searchbase.TIME_BLD].append(bld_end - bld_start)

        #run
        run_start = time.time()
        metric = 0
        metric,_ = searchbase.assessVariant(localruncmd,
                                            self.iceargs.output,
                                            self.iceargs.tfunc,
                                            Commands.callCmdDic)

        run_end = time.time()
        self.timing[searchbase.TIME_RUN].append(run_end - run_start)

        #check result
        chk_start = time.time()
        #ckretcode = 0
        ckretcode = searchbase.checkVariantResult(localcheckcmd,
                                                  Commands.callCmdDic)

        chk_end = time.time()
        self.timing[searchbase.TIME_CHK].append(chk_end - chk_start)

        self.cfgsexecuted = searchbase.variantEpilog(undoList, self.iceargs.output, metric,
                self.origmetric, 0, ckretcode, searchnodes_obj, cfgint, self.cfgsexecuted,
                searchbase.prettyprintcfg)

        logice.info("end")
        return {'loss': metric, 'status': STATUS_OK}
    #enddef
