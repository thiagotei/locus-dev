'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os, time, math, copy


from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt, IfStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm, RangeExpr,\
    Constant, AssignStmt, ID, Constant, ListMaker, FuncCall, processCallArgList,\
    Scope
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitorWScope 
from icelib.backend.genlocus import GenLocus
from icelib.util.misc import getTimingFunc

log = logging.getLogger(__name__)

TIME_CHK = 'checkcmd'
TIME_RUN = 'runcmd'
TIME_BLD = 'buildcmd'
TIME_GEN = 'gencode'
TIME_SRCH = 'search'

def convertDesiredResult(searchnodes, cfgint, revertsearch):
    log.info("start")
    for key, val in searchnodes.iteritems():
        p, n, scope = val
        if n.id in cfgint:

            #self.convertdebug.write("### About to replace {} {}.\n".format(n.id,type(n)))
            #for ent in self.optuni.entities():
                #ent.show(buf=self.convertdebug)

            # The OrBlock, OrStmt, SearchEnum replace by position given
            if type(n) is OrBlock or\
                type(n) is OrStmt or\
                type(n) is SearchEnum:
                iternode = iter(n)
                t = next(iternode)
                for i in xrange(cfgint[n.id]):
                    t = next(iternode)
                revertsearch[n.id] = t
                #print "@@@ ***",t
                #print "@@@ ---"
                #print "$$$ ***",p
                #print "$$$ ---"
                p.replace(n, t)

            elif type(n) is OptionalStmt:
                if cfgint[n.id]:
                    #get the stmt child of OptionalStmt
                    t = next(iter(n))
                    p.replace(n, t)
                else:
                    t = Constant(NoneType, None)
                    p.replace(n, t)
                revertsearch[n.id] = t

            elif isinstance(n, SearchPowerOfTwo):
                t = Constant(int, cfgint[n.id])
                p.replace(n, t)
                revertsearch[n.id] = t

            elif isinstance(n, SearchPerm):
                # Create a listmaker a convert the items to whatever type it is.
                #print "convertDesiredResult", len(cfgint[n.id]), cfgint[n.id]
                newlist = []
                for el in cfgint[n.id]:
                    newlist.append(Constant(type(el),el))
                t = ListMaker(newlist)
                p.replace(n, t)
                revertsearch[n.id] = t

            else:
                raise RuntimeError("Type {} not identified.".format(repr(n)))
            #endif type

            #self.convertdebug.write("&&& Replaced {}\n".format(n.id))
            #for ent in self.optuni.entities():
                #ent.show(buf=self.convertdebug)

        else:
            # In hierarquical spaces, only selected variables are on the final
            # space expressed by the cfgint.
            log.info("Node {} not in cfgint.".format(n.id))
            #raise RuntimeError("Could not find in the cfg node id "
            #    "{}.".format(n.id))
        #endif n.id
    #endfor p, n
#enddef

def revert2origsearchnodes(searchnodes, revertsearch):
    log.debug("Reverting optspace to the original state.")
    #self.convertdebug.write("=== Reverting \n".format())
    for _id in revertsearch:
        if _id in searchnodes:
            p, n, scope = searchnodes[_id]
            t = revertsearch[_id]
            #self.convertdebug.write("@@ {} -> {}\n".format(t.id,_id))
            #t.show(buf=self.convertdebug)
            p.replace(t, n)
        else:
            raise RuntimeError("{} id no find in original "
                    "searchnodes.".format(_id))
        #endif

    #for ent in self.optuni.entities():
    #    ent.show(buf=self.convertdebug)
    #self.convertdebug.write("=== End REVERTING \n".format())

    revertsearch.clear()
#enddef

def prettyprintcfg(searchnodes, cfgint=None, sep=", "):
    ret = []
    localcfg = cfgint or {}
    #print only the space
    for _id in sorted(searchnodes):
        p,n,s = searchnodes[_id]
        foundval = None
        if _id in localcfg:
            rescfg = localcfg[_id]
            foundval = str(rescfg)
            if isinstance(n, SearchEnum):
                foundval = str(n.values[rescfg])

        if isinstance(p, AssignStmt):
            val = p.lvalue.name
        elif isinstance(n, OrStmt):
            val = "OrStmt"
        elif isinstance(n,OptionalStmt):
            val = "OptionalStmt"
        elif isinstance(n, OrBlock):
            val = "OrBlock"
        else:
            val = str(n)

        if foundval is not None:
            ret.append(str(_id)+": "+val+" = "+foundval)
        else:
            ret.append(str(_id)+": "+val)
    return sep.join(ret)
#enddef

def variantEpilog(undoList, outputmode, metric, origmetric, cfg_id, ckretcode,
         searchnodes, cfg, cfgsexecuted, prettyprintcfg_fn):
    # Undo the if changes are in place for next tests.
    if outputmode == ICE_OUTPUT_MODE_INPLACE:
        log.debug("undolist after each run: {}".format(undoList))
        for ud in undoList:
            unwindBackup(ud[1], ud[0])
        #endfor
    #endif

    log.info("Run cfg_id: {} cfgexec: {} check: {} time: {} speedup: {} cc: {} cfg: {} ".format(cfg_id,
        cfgsexecuted, ckretcode,
        metric, None if origmetric is None else origmetric/metric,
        "X", prettyprintcfg_fn(searchnodes, cfg)))

    return cfgsexecuted
#end def

def checkVariantResult(checkcmd, call_fn):
    ckretcode = None
    runck = {'elapsed': 0.0}
    if checkcmd is not None:
        runck = call_fn(checkcmd)
        maxl = 15
        ckstdout = runck['stdout']
        ckstderr = runck['stderr']
        ckretcode = runck['retcode']
        log.info("Checking retcode: {} {} stderr: {} stdout: {}".format(
            ckretcode, checkcmd,
            ckstdout[:maxl] + ".." if len(ckstdout) > maxl else ckstdout,
            ckstderr[:maxl] + ".." if len(ckstderr) > maxl else ckstderr))
    #endif
    return ckretcode, runck['elapsed']
#end def

def callCmd(cmd, outputmode, call_fn, name):
    retcode = None
    elapsed = 0.0
    if cmd is not None and outputmode != ICE_OUTPUT_MODE_STDOUT:
        log.info("{}... {}".format(name, cmd))
        result = call_fn(cmd)
        if result['retcode']:
            log.error("\nstdout: {}\nstderr: "
                    "{}".format(result['stdout'],result['stderr']))
            raise RuntimeError("Problems on {}! Ending search...".format(name))
        #endif

        elapsed = result['elapsed']
        log.info("{} stdout:\n{}".format(name, result['stdout']))
    #endif
    return {'retcode': retcode,
            'elapsed': elapsed}
#end def

def getMetricFromResult(stdout, stderr, tfunc):
    metric = None
    timingfunc = getTimingFunc(tfunc)
    if timingfunc and stdout is not None and stderr is not None:
        log.info("Using external function to get kernel timing: {}".format(timingfunc))
        try:
            metric = timingfunc(stdout, stderr)
        except Exception as e:
            log.error("Error: {}. Problem parsing result by {}.\nStd\n {} \nErr:\n {}".format(e, tfunc,
                stdout,
                stderr))
            raise RuntimeError(e)
        #end try

        log.debug("Output:\n {} \nErr:\n {}".format(stdout, stderr))
    #endif

    return metric
#endif

def assessVariant(runcmd, outputmode, tfunc, call_fn, timeout=None):
    metric = float("inf")
    runresult = {'sdout': None, 'stderr': None, 'retcode': None, 'elapsed': 0.0}
    if runcmd is not None and outputmode != ICE_OUTPUT_MODE_STDOUT:
        ompth = os.getenv('OMP_NUM_THREADS', None)
        log.info("Running... {} | Omp threads {}".format(runcmd, ompth))
        runresult = call_fn(runcmd, timeout)
        stdout = runresult['stdout']
        stderr = runresult['stderr']
        elapsed = runresult['elapsed']
        retcode = runresult['retcode']
        if retcode is not None and retcode:
            log.error("assesstime: {}\nstdout: {}\nstderr: "
                    "{}".format(elapsed, stdout, stderr))
            raise RuntimeError("Problems on runcmd! Ending search...")

        log.info("Running assesstime: {}\nstdout:\n{}".format(elapsed, stdout))

        # External function parse metric
        if stdout is not None and stderr is not None:
            metric = getMetricFromResult(stdout, stderr, tfunc)
        #if metric is None:
        #    metric = elapsed
        #endif
    else:
        log.warn("no run cmd!")
    #endif

    return metric, runresult
#end def

def printTimingReport(timedict):
    log.info("Time Report:")
    for key, val in timedict.iteritems():
        if val:
            _sum = sum(val)
            _max = max(val)
            _min = min(val)
            _mean = _sum / len(val)
            _var = sum((xi - _mean) ** 2 for xi in val) / len(val)
            _stdev = math.sqrt(_var)
            log.info("{} (seconds) = sum: {:.3f} max: {:.3f} min: {:.3f} mean: {:.3f} var: {:.3f} stddev: {:.3f}".format(key,
                _sum, _max, _min, _mean, _var, _stdev))
        else:
            log.info("{} (seconds) = no time measurements.".format(key))
        #endif
    #endfor
#enddef

# Replace the calls on all CodeRegs of a optseq that is recursive.
# The tree generated is the replacement on all call places.
# It needs the values that limits the recursion, but these values are suposed to be known up to this point.
# The replacements is done before the search. 
def replaceRecursion():
    log.info("Start")
    log.info("End")

#input: optimization universe, list with recursive optseqs 
#output: recursion tree for each optsew  
#Caveats: this does not treat indirect recursion
def createRecursionTree(optuni, recoptseqs):
    log.info("Start")
    
    funccalls = [] # all funccalls excepts the ones that represent recursion.
    selfcalls = {} # recursive calls inside the function definition
    # find all func calls
    for ent in optuni.entities():
        senodes = FuncCall 
        visitor = GenericVisitorWScope(senodes)
        visitor.visit(ent)
        # Remove the recursion calls
        nonselfcalls = [(fcpar, fcnode, fcscop) for fcpar, fcnode, fcscop in visitor.values 
                if ent.id.name != fcnode.name.name]
        secalls = [(fcpar, fcnode, fcscop) for fcpar, fcnode, fcscop in visitor.values 
                if ent.id.name == fcnode.name.name]
        #print nonselfcalls, visitor.values
        funccalls.extend(nonselfcalls)
        selfcalls[ent] = secalls
        
        #for par, no, scp  in secalls:
        #    print "secall:"
        #    no.show()
        #    print "Parent secall:"
        #    par.show()
        #    print "==============="
        #endfor
    #endfor

    optuni.topblk.execute(optuni.topblk.scope)
    rectress = []
    for ts in recoptseqs:
        print ts.args
        optseqname = ts.id.name

        # Algo to create recursion tree:
        # 1. Get the starting argument values of the call
        # 2. Get the formula that these recursive calls apply to
        # the arguments and all the places these parameters are
        # used to know when to stop.
        # Find the return expression used to finish execution.
        # 3. Extrapole the expression and create the tree

        # The funccall for the recursive OptSeq
        # is where to place for tree.
        for fcpar, fcnode, fcscop in funccalls:
            fcallname = fcnode.name.name
            # Is this fuction on the recursion list?
            if fcallname == optseqname:
                # Find the return to use the expression as terminator of the recursion 
                senodes = IfStmt #Return 
                visitor = GenericVisitorWScope(senodes)
                visitor.visit(ts)
                retexpr = visitor.values[0][1].ifblks[0][0] # 1st item of the list, 2nd item of the tuple, and 2snd of the ifblks.
                #print type(retexpr), retexpr.show()

                #ts.show()
                log.info("executing {} args: {}".format(optseqname, fcnode.arglist))
                #fcnode.execute(fcscop)
                #arguments = fcnode 
                #print the arguments of the funccall 
                print "Func call arguments", fcnode.arglist
                #print the argument of the recursive calls
                #for recalls in selfcalls[ts]:
                #    print "RecCall",recalls[1].name,recalls[1].arglist
                #    recalls[1].arglist.show()
                scope = Scope()
                processCallArgList(fcnode.arglist, fcscop, ts.scope, scope, ts.args.args)
                print ",".join(str(k)+":"+str(v) for k,v in scope.iteritems())

                def recCheck(retexpr, reccalls, scope):
                    stop = retexpr.execute(scope)
                    #print "EITA", type(stop), stop.value, stop 
                    if not stop:
                        nodestomove = []
                        for rcpar, rcnode, rcscop in reccalls:
                            newscope = copy.deepcopy(scope)
                            # add the func block to the tree
                            processCallArgList(rcnode.arglist, scope, ts.scope, newscope, ts.args.args)
                            print "Start",",".join(str(k)+":"+str(v) for k,v in newscope.iteritems())
                            child = recCheck(retexpr, reccalls, newscope)
                            #print "rcpar", type(rcpar),rcpar.show()
                            print "secall:"
                            rcnode.show()
                            print "Parent secall:"
                            rcpar.show()
                            print "End",",".join(str(k)+":"+str(v) for k,v in newscope.iteritems())
                            print "==============="
                            #rcpar.replace(rcnode, child)
                            nodestomove.append((rcpar,child,rcnode))
                        #endfor
                        # After getting the children, gen replace
                        # on the block
                        for par, chi, no in nodestomove:
                            par.replace(no, child)
                        #endfor
                            
                        # copied the original block
                        newblock = copy.deepcopy(ts.body)

                        # return the blokc to the original state
                        for par, chi, no in nodestomove:
                            par.replace(chi, no)     
                        #endfor
                        return newblock
                    else:
                       return copy.deepcopy(ts.body)  
                    #endif
                #enddef
                
                node = recCheck(retexpr, selfcalls[ts], scope)
                node.show()
                for rcpar, rcnode, rcscop in selfcalls[ts]:
                    rcpar.replace(rcnode, node)
                    break
                GenLocus.searchmode(optuni, './cruzeiro.locus')
                #with open('./showcode.locus','w') as loc:
                #    optuni.topblk.showBlkStmts(buf=loc)
                #    print type(optuni.topblk)
                #    optuni.topblk.show()
                #    for ent in optuni.entities():
                #        ent.showCode(buf=loc)
                #    #endfor
                #endfor
            #endif
        #endfor

    #endfor
         
    log.info("End")
#enddef

#input: list of OptSeqs
#output: list of OptSeqs with recursion
def findRecursions(optseqs):
    recursions = []
    for ts in optseqs:
        optseqname = ts.id.name
        log.info("optseq _ {} _ has recursion?".format(optseqname))
        senodes = FuncCall 
        visitor = GenericVisitorWScope(senodes)
        visitor.visit(ts)
        for par, call, scop in visitor.values:
            log.info("call {}?".format(call.name))
            if call.name.name == optseqname:
                recursions.append(ts)
                log.info("YES!")
                break
            #endif
        #endfor
    #endfor

    return recursions
#enddef
