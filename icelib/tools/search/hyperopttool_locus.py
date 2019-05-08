'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import argparse, copy, time, math
import itertools
from datetime import datetime

from hyperopt import fmin, tpe, hp, STATUS_OK, STATUS_FAIL, Trials
import hyperopt.pyll.stochastic

from searchtoolinterface import AbstractSearchTool
from icelib.util.exceptions import OptimizationError, StopAfterInterruption
from icelib.util.cmds import Commands
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall, Block, OptSeqDef
from icelib.frontend.optlang.locus.nodevisitor import NodeVisitor
from icelib.backend.interpreter import topblkinterpreter
from icelib.backend.codegen import CodeGen
#from icelib.tools.search.opentunertool_locus import OpenTunerTool

import icelib.tools.search.searchbase as searchbase
import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)
argparser.add_argument('--hyrec',
                        required=False, default=False, action='store_true',
                        help='[Experimental] Expand the recursion on the Locus Language.')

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

    def update(self, node, parentscope):
        #print type(node),"  updating..."
        #print "Before",self.hierspace,"hierpointer", id(self.hierpointer)
        newnode = None
        dimlen = 1
        if type(node) is OrBlock:
            nblks = len(node.blocks)
            newlst = self.orlst #[{} for i in range(nblks)]
            #print "ids of blks",",".join([str(id(x)) for x in newlst])
            newnode = hp.choice(str(node.unqid), newlst)
        elif type(node) is OrStmt:
            nblks = len(node.stmts)
            newlst = range(nblks)
            newnode = hp.choice(str(node.unqid), newlst)
            self.spacesizetmp = len(newlst) 
        elif type(node) is SearchInteger:
            #lcmin = node.rangeexpr.min.value
            #lcmax = node.rangeexpr.max.value
            lcmin = optimizer.calcFuncExprVal(node, nscope, min).value
            lcmax = optimizer.calcFuncExprVal(node, nscope, max).value
            if lcmin > lcmax:
                logice.warn("SearchInteger {} min: {} max: {}"
                        " Incorrect!".format(node.unqid, lcmin, lcmax))
                raise ValueError
            #endif
            newnode = hp.quniform(str(node.unqid), lcmin, lcmax, 1)
            dimlen = lcmax - lcmin + 1
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        elif type(node) is SearchPowerOfTwo:
            nscope = parentscope
            #lcmin = node.rangeexpr.min.value
            #lcmax = node.rangeexpr.max.value
            lcmin = optimizer.calcFuncExprVal(node, nscope, min).value
            lcmax = optimizer.calcFuncExprVal(node, nscope, max).value
            if lcmin > lcmax:
                logice.warn("SearchPowerOfTwo {} min: {} max: {}"
                        " Incorrect!".format(node.unqid, lcmin, lcmax))
                raise ValueError
            #endif
            choicelst = [int(math.pow(2,x)) for x in
                    range(int(math.log(lcmin,2)),int(math.log(lcmax,2))+1)]
            newnode = hp.choice(str(node.unqid), choicelst)
            dimlen = len(choicelst)
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        elif type(node) is SearchEnum:
            dimlen = len(node.values)
            newnode = hp.choice(str(node.unqid), range(dimlen))
            #print "update spacesize", dimlen,type(node)
            self.spacesizetmp = dimlen
        elif type(node) is SearchPerm:
            currlist = node.set
            if isinstance(node.set, ID):
                currlist = optimizer.getListPerm(node, nscope)
            #print "View 2", currlist.values, type(currlist.values)
            _li = [it.value for it in currlist.values]
            choicelst = list(itertools.permutations(_li))
            newnode = hp.choice(str(node.unqid), choicelst)
            self.spacesizetmp = len(choicelst)
        else:
            raise NotImplementedError("Not implemented for this "
                    "type:"+str(type(node)))
        #endif
        self.hierpointer[node.unqid] = newnode
        #print "hierpointer", id(self.hierpointer)
        #for k,v in self.hierpointer.iteritems():
        #    print k,")",v
        #print "==="
    #enddef

    # Do it in pos-order
    def generic_visit(self, node):
        #print "B gen_vis", node.unqid," : ", type(node), self.spacesizetmp #" = "#, node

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
            self.update(node, self.parentscope)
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
        #print "END B gen_vis", node.unqid," : ", type(node), self.spacesizetmp #" = "#, node
    #enddef
#endclass

class HyperOptTool(AbstractSearchTool):
    """Hyperopt driver to search the optimization space. """

    TOP_BLK_STR = '_topblk_'

    def __init__(self, iceargs):
        self.iceargs = iceargs
        self.space = None
        # Total variants executed
        self.cfgsexecuted = 0
        # Total cfgs suggested avoided to be executed again
        self.cfgsrepeated = 0
        # Total cfgs suggested that violate the check bounds
        # on dependent search variables.
        self.cfgsinvalid = 0
        # Unique id for each suggested variant
        self.cfgid = -1
        # saving cfgint for each variant, indexed by cfgid
        self.mytrials = {}
        # saving a hash of the variants already evaluated
        # to avoid repetition, indexed hash from cfgint
        self.alreadyexec = {}
        # metric saved by successful hashes, indexed by cfgid
        self.trialsloss = {}
        # Roof limit: number of times of the fastest experiment so far0
        self.timeoutfactor = self.iceargs.timeoutfactor
        # Elapsed total time of fastest experiment
        self.elapsedmin = None
        # Metric time of the fastest experiment
        self.metricmin = float("inf")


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
        dictid = {n.unqid:(p,n,s) for p,n,s in visitor.searchnodes}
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

        if self.iceargs.hyrec:
            # Find, generate the tree representing recursion and replace
            # them in optuni. Recursion can only happen on OptSeqs.
            optseqslist = [os for os in self.optuni.entities() if isinstance(os, OptSeqDef)]
            recursions = searchbase.findRecursions(optseqslist)
            if recursions: 
                logice.info("recursions len {}".format(len(recursions)))
                searchbase.createRecursionTree(self.optuni, recursions)
                # remove the optseq from the optuni 
                logice.info("Removing recursive Optseq from the opt space...")
                for rec in recursions:
                    name = rec.id.name
                    del self.optuni[name]
                    logice.info("... {} removed".format(name))
            #endif
        #endif

        # Hierarchical representation of the space. traverse the space
        # conditionally.
        self.space = {}

        # Search node dict has information of parent, scope for each search node.
        self.searchnodes = {}

        # Revert search dict saves how to revert the search nodes to the
        # original state.
        self.revertsearch = {}

        # Global scope added to the search space.
        logice.debug("Starting name: {}".format(self.TOP_BLK_STR))
        self.space[self.TOP_BLK_STR], dictid, topblkspacesize = self._buildSearchNodes(self.optuni.topblk)
        self.searchnodes.update(dictid)
        logice.info("Done name: {} space size: {}".format(self.TOP_BLK_STR,
            topblkspacesize))

        totalspace = 0
        # Add each CodeReg to the search space.
        for name, ent in self.optuni.iteritems():
            logice.debug("Starting name: {}".format(name))
            self.space[name], dictid, spacesize = self._buildSearchNodes(ent)
            self.searchnodes.update(dictid)
            logice.info("Done name: {} space size: {} (incl topblk: "
                    "{})".format(name, spacesize, spacesize*topblkspacesize))
        #endfor
        #logice.info('Space generated {}'.format(self.space))

        #print "Complet space", self.space
        #TODO print out the space size.
        return True
    #enddef

    def search(self, origmetric=None):
        self.origmetric = origmetric
        self.searchstarttime = datetime.now()

        # prebuild. ATTENTION: No search variables allowed on prebuild, since it
        # happens before the search starts.
        searchobj = self.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        bld_res = searchbase.callCmd(prebuildcmd,
                             self.iceargs.output,
                             Commands.callCmdDic,
                             "Pre-Building")

        srch_start = time.time()

        trials = Trials()
        try:
            best = fmin(self.objective,
                    self.space,
                    algo=tpe.suggest,
                    max_evals=self.iceargs.ntests,
                    trials=trials,
                    show_progressbar=False)
        except StopAfterInterruption as e:
            logice.info("Search interrupted using stop-after value!")
        #endtry


        #print type(best),best, 
        #for t in trials.trials:
        #    if 'vals' in t['misc']:
        #        kv = t['misc']['vals']
        #        newkv = {k: v for k, v in kv.iteritems() if v != []}
        #        print t['tid'], t['result'], newkv

        #print "best_trial", trials.best_trial
        #inp = {k: (v[0] if type(v) is list else v) for k, v in trials.best_trial['misc']['vals'].iteritems() if v != []}
        #print "best inp", inp
        best_tid = trials.best_trial['tid']
        cfgint = self.mytrials[best_tid]
        #print "best cfgint", cfgint

        # Create and prune a temporary search nodes 
        searchnodes_obj = {j: self.searchnodes[j] for j in cfgint if j in self.searchnodes}
        #print "best searchnodes_obj", cfgint

        metric = trials.best_trial['result']['loss']
        logice.info("Final Best Result id: {} metric: {} origmetric: {} speedup: "
                "{} total cfgs: {} cfgexec: {} cfgsinvalid: {} cfgrepeated: {} config: {}".format(
                    best_tid, metric,
                    None if self.origmetric is None else self.origmetric,
                    None if self.origmetric is None else self.origmetric/metric,
                    self.cfgid+1, self.cfgsexecuted, 
                    self.cfgsinvalid, self.cfgsrepeated,
                    searchbase.prettyprintcfg(searchnodes_obj, cfgint)))

        # Converts the final best result into self.optuni to be used later.
        # For instance, on saving the best_<something>.locus file.
        searchbase.convertDesiredResult(searchnodes_obj, cfgint, self.revertsearch)
        self.finalresult = self.optuni

        srch_end = time.time()
        self.timing[searchbase.TIME_SRCH].append(srch_end - srch_start)


        searchbase.printTimingReport(self.timing)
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

        if self.iceargs.stop_after and \
            searchbase.convergenceCriteria(self.searchstarttime,
                    self.iceargs.stop_after):
            raise StopAfterInterruption()
        #endif

        self.cfgid += 1

        #print "Objective eita!", inp
        cfgint = self._createcfgint(inp)

        # Saving the cfgint, but could extract from trials using space_eval and
        # calling _createcfgint
        self.mytrials[self.cfgid] = cfgint

        # Hash to track which configurations have been ran
        hashcfg = "_".join([str(key)+"_"+str(cfgint[key]) for key in sorted(cfgint)])

        # Check if this configuration have already been executed
        if hashcfg in self.alreadyexec:
            self.cfgsrepeated += 1
            idorig = self.alreadyexec[hashcfg]

            cfgmet = float("inf")
            if idorig in self.trialsloss:
                cfgmet = self.trialsloss[idorig]
            #endif

            logice.info("Config already executed by id: {} loss: "
                    "{} hash: {} .".format(idorig, cfgmet, hashcfg))
            return {'loss': cfgmet, 'status': STATUS_FAIL}
            #return {'loss': cfgmet, 'status': STATUS_OK}
            #return {'loss': cfgmet}
        else:
            logice.info("Config not executed yet. hash: {} .".format(hashcfg))
            self.alreadyexec[hashcfg] = self.cfgid
        #endif

        #print "cfgint",cfgint
        #print "searchnodes",len(self.searchnodes), self.searchnodes

        # Create and prune a temporary search nodes 
        searchnodes_obj = {j: self.searchnodes[j] for j in cfgint if j in self.searchnodes}

        #print "Current searchnodes",len(searchnodes_obj), searchnodes_obj

        # check bounds
        logice.info("@@@ cfg_id: {} -> {}".format(self.cfgid,
            searchbase.prettyprintcfg(searchnodes_obj, cfgint)))

        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(searchnodes_obj, cfgint)
        except Exception as e:
            # Code generation failed, go to next!
            self.cfgsinvalid += 1
            #logice.exception(e)
            logice.warn(e)
            # Fixed What to return when experiment fail?
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}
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
                    self.optuni, self.iceargs, self.cfgid)
            gencode_end = time.time()

            self.timing[searchbase.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            #return {'status': STATUS_FAIL}
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to when experiment fail?
            #return {'status': STATUS_FAIL}
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}

        finally:
            searchbase.revert2origsearchnodes(searchnodes_obj,
                    self.revertsearch)
            logice.debug("Returned the optuni to original state.")
        #end try

        # build, compile
        bld_res = searchbase.callCmd(localbuildcmd,
                             self.iceargs.output,
                             Commands.callCmdDic,
                             "Building")
        self.timing[searchbase.TIME_BLD].append(bld_res['time'])

        # calc timeout value
        if self.iceargs.timeout and self.elapsedmin is not None:
            timeout = self.elapsedmin * self.timeoutfactor
            logice.info("Timeout (sec) on next assessment: {}".format(timeout))
        else:
            timeout = None
            logice.info("NO timeout on next assessment!")
        #endif

        # run
        metric, runres = searchbase.assessVariant(localruncmd,
                                            self.iceargs.output,
                                            self.iceargs.tfunc,
                                            Commands.callCmdDic,
                                            timeout)
        self.timing[searchbase.TIME_RUN].append(runres['time'])

        # calculation to update the max time of a an experiment(timeout)
        # the elapsedmin is taken from the fastest valid experiment
        if metric < self.metricmin:
            self.elapsedmin = runres['time']
            self.metricmin = metric
        #endif

        # check result
        ckelapsed = 0.0
        ckretcode = None
        # only check if retcode is returned (e.g., no timeout)
        if runres['returncode'] is not None:
            ckretcode, ckelapsed = searchbase.checkVariantResult(localcheckcmd,
                                                  Commands.callCmdDic)
        #endif
        self.timing[searchbase.TIME_CHK].append(ckelapsed)

        # Number of configurations executed
        self.cfgsexecuted += 1

        searchbase.variantEpilog(undoList, self.iceargs.output, metric,
                self.origmetric, self.cfgid, ckretcode,
                searchnodes_obj, cfgint, self.cfgsexecuted,
                searchbase.prettyprintcfg, self.searchstarttime)

        self.trialsloss[self.cfgid] = metric
        logice.info("end")
        return {'loss': metric, 'status': STATUS_OK}
    #enddef
