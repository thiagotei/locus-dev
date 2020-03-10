'''
@author: thiago
'''

import logging, sys, os, time, math, copy
from datetime import datetime

import icelib.frontend.optlang.locus.locuscfg as lcfg
import icelib.frontend.optlang.locus.dataflowopts as dfw
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitorWScope, \
        GenericVisitorUpdateId, GenericVisitorCond, SpecialNodePathVisitorCond
from icelib.frontend.optlang.locus.locusast import LocusNode, OrStmt, OptionalStmt, IfStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, ListMaker, FuncCall, processCallArgList,\
    Scope, Argument, OptSeqDef, CodeRegDef, _assignID, _lookupID
from icelib.backend.genlocus import GenLocus
#from icelib.frontend.optlang.locus.optimizer import findScopeIdNew

log = logging.getLogger(__name__)

def createOPTRecursionTree(optuni, recoptseqs, iceargs):
    log.info("Start")

    funccalls = [] # all funccalls excepts the ones that represent recursion.
    #selfcalls = {} # recursive calls inside the function definition
    #ifstmts = {}

    # find all func calls
    for ent in optuni.entities():
        senodes = IfStmt, FuncCall 
        visitor = GenericVisitorWScope(senodes)
        visitor.visit(ent)
        # Remove the recursion calls
        nonselfcalls = [(fcpar, fcnode, fcscop) for fcpar, fcnode, fcscop in visitor.values 
                if isinstance(fcnode, FuncCall) and ent.id.name != fcnode.name.name]
        #secalls = [(fcpar, fcnode, fcscop) for fcpar, fcnode, fcscop in visitor.values 
        #        if isinstance(fcnode, FuncCall) and ent.id.name == fcnode.name.name]
        #ifnodes = [(stpar, stmt, stscop) for stpar, stmt, stscop in visitor.values
        #        if isinstance(stmt, IfStmt)]
        #print nonselfcalls, visitor.values
        funccalls.extend(nonselfcalls)
        #selfcalls[ent] = secalls
        #ifstmts[ent] = ifnodes
    #endfor

    #optuni.topblk.execute(optuni.topblk.scope, inplace=True)

    #
    # optimize the topblk before anything else
    #
    dfw.combinedCfgAstOpts(optuni.topblk)

    # get reachdef of exit node
    topentry = lcfg.LocusCFG.ast2cfg(optuni.topblk)
    dfw.ReachingDefs.exec(topentry)
    bbdict = lcfg.LocusCFG.dictfycfg(topentry)
    exitnd = None
    for nd in bbdict.values():
        if nd.isexit():
            exitnd = nd
            break
    ##

    topblkOUT = set()
    if nd is not None:
        #print(len(exitnd.stmtsIN))
        log.debug("Exit nd OUT: "+"; ".join([str(a) for a in nd.OUT]))
        topblkOUT = nd.OUT
    #print("Exit nd IN: ", exitnd.stmtsIN[0]) 

    rectress = []
    for ts in recoptseqs:
        #print ts.args
        optseqname = ts.id.name

        interbody = copy.deepcopy(ts.body) 

        for fcpar, fcnode, fcscop in funccalls:
            fcallname = fcnode.name.name
            # Is this fuction on the recursion list?
            if fcallname == optseqname:
                #ts.show()
                log.info("executing {} args: {}".format(optseqname, fcnode.arglist))
                #fcpar.show()

                # get params for the 1st call of the recursive OptSeq in the CodeSeq.
                # Needs to analyze it first.
                mainentry = lcfg.LocusCFG.ast2cfg(fcpar)  

                #lcfg.LocusCFG.drawcfg(mainentry, iceargs.rundirpath+"/befrecdef"+"_exprec") 

                dfw.ReachingDefs.exec(mainentry, entryout=topblkOUT)

                # Find on graph the call and the reaching definitions of the calls
                cfgcallstmts = lcfg.LocusCFG.findStmts(mainentry, FuncCall, 
                        lambda s: True if s == fcnode else False)
                              
                # looking for the parent call
                # add the AST parent of funccalls to the structure
                callstmts = []
                for bbid, stmt, IN in cfgcallstmts:
                    if stmt == fcnode:
                        callstmts.append((bbid, stmt, IN, fcpar))
                    else:
                        raise RuntimeError("Could not find node to add parent.")
                    #
                ##

                #interbody.show()

                it = 0

                #lcfg.LocusCFG.drawcfg(mainentry, iceargs.rundirpath+"/"+str(it)+"_exprec") 

                anycalls = True if len(callstmts) > 0 else False
    
                while anycalls:
                    it += 1

                    log.info(f"it: {it}")

                    nextcallstmts = []
                    for bbid, stmt, IN, parstmt in callstmts:
                        tmpnextbody = copy.deepcopy(interbody) 

                        # add actual arguments to the beginning of the body
                        for i, farg in enumerate(ts.args.args): 
                            if isinstance(farg, Argument):
                                # i'd say that all the formal arguments are only id
                                lhs = copy.deepcopy(farg.id)
                                #print("lhs:")
                                #lhs.show()
                            else:
                                raise RuntimeError("Expecting Formal as Argument type, received ",type(farg))
                            #
                            
                            actarg = stmt.arglist[i]
                            if isinstance(actarg, Argument):
                                if actarg.id is not None and \
                                        actarg.expr is not None:
                                    if actarg.id.name != lhs.name:
                                        raise RuntimeError(f"Caught on order of parameters! ARG RHS: {actarg.id.name} != {lhs.name} ?")
                                    #

                                    rhs = copy.deepcopy(actarg.expr)  

                                elif actarg.expr is not None:
                                    rhs = copy.deepcopy(actarg.expr)  

                                elif actarg.id is not None: 
                                    rhs = copy.deepcopy(actarg.id)  
                                #

                            else:
                                raise RuntimeError("Expecting Actual as Argument type, received ",type(actarg))
                            #
                            #print("rhs:")
                            #rhs.show()
                            argstmt = AssignStmt(AssignStmt.EQUAL, lhs, rhs)                  
                            tmpnextbody.stmts.insert(0, argstmt)
                        ##
                        #print(tmpnextbody)

                        #tmpentry = lcfg.LocusCFG.ast2cfg(tmpnextbody)

                        #lcfg.LocusCFG.drawcfg(tmpentry, iceargs.rundirpath+"/"+str(it)+"_bef_exprec") 

                        # Optimize and prune the code
                        props, folds, deaths = dfw.combinedCfgAstOpts(tmpnextbody, entryout=topblkOUT)
                        log.info("it: "+str(it)+" props: "+str(props)+" folds: "+str(folds)+" deaths: "+str(deaths))
                        
                        # Recreate the cfg again because the ast might have changed
                        # and structural changes only in AST, to reflect in the CFG
                        # needs to create it again
                        tmpentry = lcfg.LocusCFG.ast2cfg(tmpnextbody)
                        dfw.ReachingDefs.exec(tmpentry, entryout=topblkOUT)

                        #lcfg.LocusCFG.drawcfg(tmpentry, iceargs.rundirpath+"/"+str(it)+"_exprec") 

                        # find recursive calls that are still in the code
                        cfgtmpnextcalls = lcfg.LocusCFG.findStmts(tmpentry, FuncCall, 
                            lambda s: True if s.name.name == optseqname else False)
                        #nextcallstmts.append(tmpnextcalls)
                        #log.info(f'cfgtmpnextcalls: {cfgtmpnextcalls}')

                        # find the node in the AST along with parent.
                        # replace the call with created body
                        vis = GenericVisitorCond(FuncCall,
                                #cond=lambda s: True)
                            cond=lambda s: True if s.name.name == optseqname else False)
                                #cond=lambda s: True if s == stmt else False)
                        vis.visit(tmpnextbody)
                        
                        # looking for the parent call
                        # add the AST parent of funccalls to the structure
                        for nextbbid, nextstmt, nextIN in cfgtmpnextcalls:
                            for otherpar, otherstmt in vis.values: 
                                if nextstmt == otherstmt:
                                    nextcallstmts.append((nextbbid, nextstmt, nextIN, otherpar))
                                    break
                                #
                            ##
                        ##

                        parstmt.replace(stmt, tmpnextbody)
                    ##
                    callstmts = nextcallstmts
                    anycalls = True if len(callstmts) > 0 else False
                ##
            #
        ##
    ##

    # After so much change reset the node unqid. 
    # It matters for the optimizations ahead.
    LocusNode.resetidcounter()
    splst = [(n, s) for n, s in optuni.allspaces()]
    for name, sp in sorted(splst, key=lambda tup: tup[0]):
        visitor = GenericVisitorUpdateId()
        visitor.visit(sp)
        log.info("Reset nodes id: {} id: {}".format(name, sp.unqid))
    #endfor

    if iceargs.debug or iceargs.saveexprec:
        exprecfile = iceargs.rundirpath+"/"+"bef_expandedrec.locus"
        log.debug("Generating expanded recursion before in {} ...".format(exprecfile))
        GenLocus.searchmode(optuni, exprecfile)
        log.info("Generated expanded recursion before in {} .".format(exprecfile))
    #endif

    # Remove all the OR Blocks that has RecursionStopped FuncCall
    # This is a way to prune the way for useless cases 
    for name, sp in sorted(splst, key=lambda tup: tup[0]):
        visitor = SpecialNodePathVisitorCond(tgtnodetype=FuncCall, 
                               parenttype=OrBlock, 
                               cond=lambda s: True if s.name.name == "RecursionStopped" else False)
        visitor.visit(sp)
        log.info(f"Prunning OrBlocks from id: {name} found: {len(visitor.values)} {visitor.values}")
    #endfor

    # Recalculate the scope. not sure is the correct place if there are multiple
    # calls to a recursive optset.
    log.info("Recreating the scope to account for all the changes...")
    optuni.createscope()
    log.info("Done scope.")

    if iceargs.debug or iceargs.saveexprec:
        exprecfile = iceargs.rundirpath+"/"+"aft_expandedrec.locus"
        log.debug("Generating expanded recursion in {} ...".format(exprecfile))
        GenLocus.searchmode(optuni, exprecfile)
        log.info("Generated expanded recursion in {} .".format(exprecfile))
    #endif

#enddef
