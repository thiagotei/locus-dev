'''

@author: thiago
'''
import logging, sys, os
import argparse, copy, time, math
from datetime import datetime

from .searchtoolinterface import AbstractSearchTool, argparser as absstparser
from icelib.backend.interpreter import topblkinterpreter
from icelib.backend.codegen import CodeGen
from icelib.tools.search.handlers.defaulthandlers import PrebuildHandler,\
        BuildHandler, EvalHandler, CheckHandler, ResultHandler
from icelib.tools.search.context.searchctxhy import SearchCtxHY
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT, bcolors,\
    ICE_TOP_BLK_STR, ICE_CLR_INITSEED
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall, Block, OptSeqDef
import icelib.tools.search.searchbase as searchbase


argparser = argparse.ArgumentParser(add_help=False,
                                    parents=[absstparser])

logice = logging.getLogger(__name__)

class ChocoOptTool(AbstractSearchTool):
    """Chocalate driver to navigate the optimization space. """

    def __init__(self, iceargs, 
            searchctx=SearchCtxHY,
            prebuildhandler=PrebuildHandler,
            buildhandler=BuildHandler,
            evalhandler=EvalHandler,
            checkhandler=CheckHandler,
            resulthandler=ResultHandler):

        self.ctx = searchctx(iceargs,
                               None,
                               None,
                               prebuildhandler,
                               buildhandler,
                               evalhandler,
                               checkhandler,
                               resulthandler) 

        self.space = None
        # Initial configuration
        self.__seedcfg = {}
        self.finalresult = None
    ###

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
        #print(visitor.hierpointer)
        #for k,v in visitor.hierpointer.items():
        #    print(str(k)+": ",v.pprint(sys.stdout)," --")
        #    print str(k)+": ",v

        initseed = visitor.searchndinit

        return visitor.hierpointer, dictid, initseed, spacesize
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        logice.debug("start")
        self.ctx.optuni = copy.deepcopy(inpoptuni)
        self.ctx.parsedsrcfiles = parsedsrcfiles
        self.ctx.orighashes = orighashes

        if self.ctx.iceargs.equery:
            loreprj.queryOpt(self.ctx.optuni, self.ctx.parsedsrcfiles, self.ctx.iceargs)
            log.info("Queries information collected and replaced.")
        #endif

        if self.ctx.iceargs.exprec:
            searchbase.expandRecursion(self.ctx.optuni, self.ctx.iceargs)
        #endif

        # Hierarchical representation of the space. traverse the space
        # conditionally.
        self.space = {}

        # Search node dict has information of parent, scope for each search node.
        self.ctx.searchnodes = {}

        # Revert search dict saves how to revert the search nodes to the
        # original state.
        self.ctx.revertsearch = {}

        totalspace = 0
        topblkspacesize = 0

        # Add each CodeReg to the search space.
        for name, ent in self.ctx.optuni.allspaces():
            logice.debug("Adding codereg {}{}{} to the space...".format(
                bcolors.OKBLUE, name, bcolors.ENDC))

            #print name,":\n",ent
            self.space[name], dictid, initseed, spacesize = self._buildSearchNodes(ent)
            self.ctx.searchnodes.update(dictid)

            if name == ICE_TOP_BLK_STR:
                topblkspacesize = spacesize
            #endif

            logice.info("Done adding codereg {}{}{} to space. space size: {} (incl topblk: "
                    "{})".format(bcolors.OKBLUE, name, bcolors.ENDC,
                        spacesize, spacesize*topblkspacesize))
            #totalspace *= spacesize
            totalspace = totalspace * spacesize if totalspace > 0 else spacesize

            # Aggregate the seed from all ent
            if self.ctx.iceargs.initseed:
                self.__seedcfg[name] = initseed
            #endif
        #endfor

        if self.ctx.iceargs.initseed:
            raise NotImplementedError("initseed not implemented yet. "
                                      "not sure choco accepts it.")
        ##

        return True
    ###

    def search(self, origmetric=None, origres=None):
        self.ctx.searchstarttime = datetime.now()

        self.ctx.origmetric = origmetric
        self.ctx.origres = origres
        logice.info("Orig metric {}.".format(self.ctx.origmetric))

        # prebuild handler
        # prebuild. ATTENTION: No search variables allowed on prebuild, since it
        # happens before the search starts.
        searchobj = self.ctx.optuni.search
        prebuildcmd = searchobj.execute(searchobj.prebuildcmd)
        logice.info("prebuildcmd {}  type {}".format(prebuildcmd, type(prebuildcmd)))
        if prebuildcmd is not None and \
           prebuildcmd and \
           self.ctx.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
            logice.info("trying to execute it!")
            self.ctx.prebldhand.run(prebuildcmd)
        #endif

        srch_start = time.time()

        try:

            with self.ctx.resulthandler(self.ctx) as rh:
                self.ctx.reshandobj = rh
                best = fmin(self.objective,
                            self.space,
                            algo=self.hypalg,#algo=tpe.suggest,
                            max_evals=self.ctx.ntests,
                            trials=trials,
                            points_to_evaluate=pnts_to_eval,
                            show_progressbar=False)
            #endwith
        except StopAfterInterruption as e:
            logice.info("Search interrupted using stop-after value!")

        except KeyboardInterrupt as e:
            logice.info("Shutdown requested...exiting")

        finally:
            bestmetric = None
            cfgint = None
            best_tid = None

            srch_end = time.time()
            self.ctx.timing[searchbase.TIME_SRCH].append(srch_end - srch_start)

            searchbase.printTimingReport(self.ctx.timing)
        ##endtry
    ###

    def objective(self, inp):
        logice.info("### start (search time {} (sec))".format(
            (datetime.now() - self.ctx.searchstarttime).total_seconds()))

        if self.ctx.iceargs.stop_after and \
            searchbase.convergenceCriteria(self.ctx.searchstarttime,
                    self.ctx.iceargs.stop_after):
            raise StopAfterInterruption()
        #endif

        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(self.ctx.searchnodesPr, cfgint)

        except BoundsException as e:
            # Code generation failed, go to next!
            self.ctx.incCfgsInv()
            #logice.exception(e)
            logice.warning(e)
            # Fixed What to return when experiment fail?
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}
        #end except

        searchobj = self.ctx.optuni.search

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            searchbase.convertDesiredResult(self.ctx.searchnodesPr, cfgint,
                    self.ctx.revertsearch)

            ###
            # Evaluate the global scope.
            # before interpreting global scope need to add the global scope
            # search variables need to be added to global scope.
            topblkinterpreter(self.ctx.optuni.topblk)

            ###
            # Evaluate the search def block statements that may depend on the
            # global scope.
            localbuildcmd = searchobj.execute(searchobj.buildcmd)
            localruncmd = searchobj.execute(searchobj.runcmd)
            localcheckcmd = searchobj.execute(searchobj.checkcmd)
            #endfor

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))
            gencode_start = time.time()
            undoList = CodeGen.genCode(self.ctx.parsedsrcfiles, self.ctx.orighashes, 
                    self.ctx.optuni, self.ctx.iceargs, varcfgid)
            gencode_end = time.time()

            self.ctx.timing[searchbase.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            self.ctx.cfgserror += 1
            #return {'status': STATUS_FAIL}
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}

        except Exception as e:
            self.ctx.cfgserror += 1
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to when experiment fail?
            #return {'status': STATUS_FAIL}
            return {'loss':float("inf"), 'status': STATUS_FAIL}
            #return {'loss':float("inf"), 'status': STATUS_OK}

        else:
            if self.ctx.iceargs.output != ICE_OUTPUT_MODE_STDOUT:
                metric, evalstat = searchbase.empiricalEvaluation(self.ctx,
                                                                  localbuildcmd, localruncmd,
                                                                  localcheckcmd, cfgint)

                if evalstat == searchbase.EVAL_TIMEOUT:
                    self.ctx.cfgstimeout += 1
            #endif

        finally:
            searchbase.revert2origsearchnodes(self.ctx.searchnodesPr,
                    self.ctx.revertsearch)
            logice.debug("Returned the optuni to original state.")
        #end try

        searchbase.variantEpilog(undoList, self.ctx.iceargs.output)

        self.trialsloss[varcfgid] = metric
        logice.info("end")
        return {'loss': metric, 'status': STATUS_OK}
    ###
####
