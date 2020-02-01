'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging, copy, os

from icelib.frontend.optlang.locus.locusast import ID, Constant, AssignStmt, \
SearchEnum, SearchPowerOfTwo, Scope, ListMaker, SeqCall, BinaryOp, IfStmt, \
GetEnvCall, _assignID
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor, \
GenericVisitorCond, GenericVisitorWScope, NodePathVisitor
from icelib.util.exceptions import BoundsException

log = logging.getLogger("LocusOptimizer")

# Replace all the getenv with their values in the env.
# this is useful to some optimizations that require the variable valuable
# before interpreting time. So, before the everything starts it goes
# to the environment and replace the getenv nodes.
def replEnvVars(optuni):
    log.debug("starting replacing env vars...")
    #go through all the entities
    for ent in optuni.topblk, optuni.entities():
        # find all the getenv nodes
        visitor = GenericVisitorCond(GetEnvCall, None, cond=lambda n: True)
        visitor.visit(ent)

        # go through vars
        for genvpar, genv in visitor.values:
            #log.debug("{} - {}".format(type(genv.inp),genv))
            # get  their value
            if isinstance(genv.inp, Constant):
                res = genv.execute(None) #os.getenv(genv.inp, None)
                #log.debug("{} {}".format(type(res), res))
                if res is not None:
                    # replace
                    genvpar.replace(genv, res)
                    log.info("Replacing getenv({}) by {}".format(genv.inp, res))
                else:
                    log.warning("Not successful geting env var {}!".format(genv.inp))
                #endif
            else:
                log.warning("Not replacing {}. Only getenv with a constant string parameter can "
                        "be replaced for now! No action "
                        "required.".format(genv.inp))
            #
        #endfor
    #endfor
    log.debug("finished.")
# enddef

# receives the expression inside the searchable variable, get all possible 
# values of the variables and applied the func on them. This func return a 
# single value.
# this is for searchable variables based on another searchable variables.
# For now, searchable variables cannot depend on variables that are function(OptSeq)
# parameter or on runtime values that are not deterministic across multiple
# executions in the search mode. The search variables needs to be based on
# values that defined when optimization space is defined.
# 08/05/2018 This implementation is not very robust. It just get the last write
# as the max value, does not consider flow control with different writes. The
# ideal would be to have  CFG and use-def chain to use as the max possible
# value.
def calcFuncExprVal(expr, scope, func):
    retval = None

    log.debug("start")

    myexpr = copy.deepcopy(expr)
    if isinstance(expr, SearchPowerOfTwo) or \
        isinstance(expr, SearchEnum):
        retval = resolveSearchVals(myexpr, scope, func)
    else:
        retval = findFuncVal(myexpr, scope, func)

    return retval

def findFuncVal(expr, exprscope, func):
#    print "findFuncVal start:", expr

    if expr.children():
        for info, termo in expr.children(): 
            term_new = resolveSearchVals(termo, exprscope, func)

            if termo != term_new:
#                print "  findFuncVal replace:", termo," by ", term_new
                expr.replace(termo, term_new)

#        print "  findFuncVal execute: ", expr
        # No vars on the expression
        resexpr = expr.execute(None)

    else:
        if isinstance(expr, ID):
#            print "  findFuncVal ID: ", expr
            #if the expr is a Var needs to check on the built scope.
            #resexpr = findScopeId(expr, exprscope, func)
            resexpr = resolveSearchVals(expr, exprscope, func)
        else:
            resexpr = expr

#    print "findFuncVal end:", resexpr
    return resexpr

def resolveSearchVals(termo, exprscope, func):
    term_old = termo
    if isinstance(termo, ID):
        #currscope[term] = findScopeId(term, exprscope, func)
        term_old = findScopeId(termo, exprscope, func)
#        print "  resolveSearchVals term ID", term_old

    if isinstance(term_old, SearchPowerOfTwo):
        if func == max:
            term_new = findFuncVal(term_old.rangeexpr.max, exprscope, func)
        elif func == min:
            term_new = findFuncVal(term_old.rangeexpr.min, exprscope, func)
        else:
            raise RuntimeError("optmizer/resolveSearchVals func not recognized")

#        print "  resolveSearchVals SearchPO2 ->", term_new

    elif isinstance(term_old, SearchEnum):
        reslist = []
        for enumv in term_old.values:
            reslist.append(findFuncVal(enumv, exprscope, func))
        term_new = func(reslist, key=lambda x: x.value)
#        print "  resolveSearchVals/reslist SearchEnum ->", term_new 

    else:
        term_new = term_old
#                term_new = findFuncVal(term_old, exprscope, func)
#        print "  resolveSearchVals Else ->",term_new

    return term_new

def findScopeId(expr_id, exprscope, func):
#    print "findScopeId start:", expr_id
    scope = exprscope
    varname = expr_id.name
    ressubexpr = None

#        print "dictid/varname:", varname
    #get the last write on idval
    while scope != None:
        if scope.node:
            visitor = GenericVisitorCond(AssignStmt, None,
                    cond=lambda n: True if n.lvalue.name == varname else False)
    #        print "Node ", scope.node 
            visitor.visit(scope.node)
#            print "  findScopeId Cond", visitor.values
            if visitor.values:
                value = visitor.values[::-1][0][1].rvalue
            else:
                value = []
        else:
            #higher scope
            value = scope[varname]
#            print "  findScopeId last scope", value

        if value:
            # Needs a deep copy in case of replace. Do not want to change the
            # original Locus AST
            cpvalue = copy.deepcopy(value)
            if isinstance(value, Constant) or \
                isinstance(value, SearchPowerOfTwo) or \
                isinstance(value, SearchEnum):
                ressubexpr = cpvalue
            else :
                ressubexpr = findFuncVal(cpvalue, scope, func)

#            print "  findScopeId ", ressubexpr
            break
        else:
            scope = scope.parent

#    print "findScopeId end:", expr_id
    return ressubexpr

##########################################
##########################################
#
def findFuncValCheckBounds(expr, exprscope, func, cfg):
#    print "findFuncVal start:", expr

    if expr.children():
        for info, termo in expr.children(): 
            term_new = resolveSearchValsCheckBounds(termo, exprscope, func, cfg)

            if termo != term_new:
#                print "  findFuncVal replace:", termo," by ", term_new
                expr.replace(termo, term_new)

#        print "  findFuncVal execute: ", expr
        # No vars on the expression
        resexpr = expr.execute(None)

    else:
        if isinstance(expr, ID):
#            print "  findFuncVal ID: ", expr
            #if the expr is a Var needs to check on the built scope.
            #resexpr = findScopeId(expr, exprscope, func)
            resexpr = resolveSearchValsCheckBounds(expr, exprscope, func, cfg)
        else:
            resexpr = expr

#    print "findFuncVal end:", resexpr
    return resexpr

def resolveSearchValsCheckBounds(termo, exprscope, func, cfg):
    term_old = termo
    if isinstance(termo, ID):
        #currscope[term] = findScopeId(term, exprscope, func)
        term_old = findScopeIdCheckBounds(termo, exprscope, func, cfg)
#        print "  resolveSearchVals term ID", term_old

    if isinstance(term_old, SearchPowerOfTwo):
        if term_old.unqid in cfg:
            term_new = Constant(int, cfg[term_old.unqid])
        else:
            raise RuntimeError("optmizer/resolveSearchValsCheckBounds SPO2 not found node.")

#        print "  resolveSearchVals SearchPO2 ->", term_new

    elif isinstance(term_old, SearchEnum):
        if term_old.unqid in cfg:
            term_new = Constant(int, cfg[term_old.unqid])
        else:
            raise RuntimeError("optmizer/resolveSearchValsCheckBounds SEN not found node.")

#        print "  resolveSearchVals/reslist SearchEnum ->", term_new 

    else:
        term_new = term_old
#                term_new = findFuncVal(term_old, exprscope, func)
#        print "  resolveSearchVals Else ->",term_new

    return term_new

def findScopeIdCheckBounds(expr_id, exprscope, func, cfg):
#    print "findScopeId start:", expr_id
    scope = exprscope
    varname = expr_id.name
    ressubexpr = None

#        print "dictid/varname:", varname
    #get the last write on idval
    while scope != None:
        if scope.node:
            visitor = GenericVisitorCond(AssignStmt, None,
                    cond=lambda n: True if n.lvalue.name == varname else False)
    #        print "Node ", scope.node 
            visitor.visit(scope.node)
#            print "  findScopeId Cond", visitor.values
            if visitor.values:
                value = visitor.values[::-1][0][1].rvalue
            else:
                value = []
        else:
            #higher scope
            value = scope[varname]
#            print "  findScopeId last scope", value

        if value:
            # Needs a deep copy in case of replace. Do not want to change the
            # original Locus AST
            cpvalue = copy.deepcopy(value)
            if isinstance(value, Constant) or \
                isinstance(value, SearchPowerOfTwo) or \
                isinstance(value, SearchEnum):
                ressubexpr = cpvalue
            else :
                ressubexpr = findFuncValCheckBounds(cpvalue, scope, func, cfg)

#            print "  findScopeId ", ressubexpr
            break
        else:
            scope = scope.parent

#    print "findScopeId end:", expr_id
    return ressubexpr

# Check after a the search variable replaced by the results of a search.
def checkBounds(searchnodes, cfg):

    for key, value in searchnodes.items():
        _, node, scope = value

        if isinstance(node, SearchPowerOfTwo):
            mynode = copy.deepcopy(node)

            # get the value max and min of node
            # when find a searchable var check its value on the cfg
            #_max =  resolveSearchValsCheckBounds(mynode.rangeexpr.max, scope, max, cfg)
            _max =  findFuncValCheckBounds(mynode.rangeexpr.max, scope, max, cfg)
            #_min =  resolveSearchValsCheckBounds(mynode.rangeexpr.min, scope, min, cfg)
            _min =  findFuncValCheckBounds(mynode.rangeexpr.min, scope, min, cfg)
            if isinstance(_max, Constant):
                _max = _max.value
            if isinstance(_min, Constant):
                _min = _min.value
            #print "_max",_max,"min",_min, "cfg", cfg[mynode.id] 

            if cfg[mynode.unqid] < _min or cfg[mynode.unqid] > _max:
                raise BoundsException("optmizer/checkBounds search node "+str(node.unqid)+
                        " = "+str(cfg[node.unqid])+" NOT in the range min "+str(_min)+
                        " max "+str(_max)+" .")
            else:
                log.info("Cfg node "+str(node.unqid)+" = "+str(cfg[mynode.unqid])+" VALID in "
                        "range: "+str(_min)+" .. "+str(_max)+" .")


##########################################
##########################################
# Resolve variables/ID in search types.
# This was specifically designed for SearchPerm working with seq. 
# More tests required.

def findScopeIdPerm(expr_id, exprscope):
    #print "findScopeIdPerm start:", expr_id
    scope = exprscope
    varname = expr_id.name
    ressubexpr = None

    #print "dictid/varname:", varname
    #get the last write on idval
    while scope != None:
        if scope.node:
            visitor = GenericVisitorCond(AssignStmt, None,
                    cond=lambda n: True if n.lvalue.name == varname else False)
            #print "Node ", scope.node 
            visitor.visit(scope.node)
            #print "  findScopeIdPerm Cond", visitor.values
            if visitor.values:
                #value = visitor.values[::-1][0][1].rvalue
                value = visitor.values[-1][1].rvalue
            else:
                value = []
        else:
            #higher scope
            value = scope[varname]
            #print "  findScopeIdPerm last scope", value

        if value:
            # Needs a deep copy in case of replace. Do not want to change the
            # original Locus AST
            #print "findScopeIdPerm 1"
            cpvalue = copy.deepcopy(value)
            #print "***",cpvalue
            cpvalue.show()
            if isinstance(cpvalue, ListMaker):
                ressubexpr = cpvalue
            elif isinstance(cpvalue, SeqCall):
               #print "findScopeIdPerm %%%%%%"
                if isinstance(cpvalue.min, ID):
                    scope[cpvalue.min.name] = findScopeIdPerm(cpvalue.min, scope)
                if isinstance(cpvalue.max, ID):
                    tmp = findScopeIdPerm(cpvalue.max, scope)
                   #print "##&##& findScopeIdPerm", tmp, type(tmp)
                    scope[cpvalue.max.name] = tmp
                if isinstance(cpvalue.step, ID):
                    scope[cpvalue.step.name] = findScopeIdPerm(cpvalue.step, scope)
                #print "Seqcall", value, value.max, type(value.max)
                #print "_%_%_",scope
                ressubexpr = cpvalue.execute(scope)
            elif isinstance(cpvalue, ID):
                #print "What to do here?", value, type(value)
                ressubexpr = findScopeIdPerm(cpvalue, scope)
            elif isinstance(cpvalue,Constant):
                ressubexpr = cpvalue
            else:
                raise RuntimeError("What to do here? node value {}".format(type(cpvalue)))

            #print "  findScopeIdPerm", ressubexpr
            break
        else:
            scope = scope.parent

#    print "findScopeId end:", expr_id
    return ressubexpr

def getListPerm(permnode, scope):

    if isinstance(permnode.set, ID):
        ret =  findScopeIdPerm(permnode.set, scope)

    if not isinstance(ret, ListMaker):
        raise RuntimeError

    return ret


##########################################
##########################################
# Resolve variables/ID for recursive expansion.
# Different than findScopeIdPerm because it checks the current scope before looking for assignments.

def findScopeIdNew(expr_id, exprscope):
    #print "findScopeIdNew start:", expr_id
    scope = exprscope
    ressubexpr = None
    if isinstance(expr_id, ID):
        varname = expr_id.name

        #print "dictid/varname:", varname
        #get the last write on idval
        while scope is not None:
            #print "scope...", id(scope), scope
            if varname in scope and scope[varname] is not None:
                #print "Found",varname,"on scope..."
                ressubexpr = scope[varname]
                break

            elif scope.node:
                #print "Looking for assgn...",varname, expr_id.unqid
                visitor = GenericVisitorCond(AssignStmt, None,
                        cond=lambda n: True if n.lvalue.name == varname else False)
                #print "Node ", scope.node 
                visitor.visit(scope.node)
                #print "  findScopeIdNew Cond val:",varname, visitor.values
                if visitor.values:
                    # Get the lastest assign, acess the second member which is
                    # the assignment object. First is the parent.
                    #value = visitor.values[::-1][0][1].rvalue

                    # If there are more than one assigment needs to see which is
                    # valid. For instance, is there a if or get latest one.
                    if len(visitor.values) > 1:
                        #log.debug("More than one assignment. Work ahead:")
                        # the idea to traverse from the end of the list of
                        # assignment and get the latest one valid that happens before the
                        # use.
                        value = []

                        #list of assignmente in reversed order
                        revass = visitor.values[::-1]

                        # goes throgh all the assignemtns
                        for par, node in revass:
                            #log.debug("rev assign {} {} ".format(node.unqid,
                            #    node))

                            #checks if it happens before the use
                            if node.unqid < expr_id.unqid:
                                vispath = NodePathVisitor(node)
                                vispath.visit(scope.node)

                                validass = True
                                #go through the nodes on the path to the
                                # assignment and look for the if to check 
                                # if it is reachable.
                                for vpar, vno, vscp in vispath.pathnodes:
                                    if isinstance(vpar, IfStmt):
                                        #log.debug("checking ifsmt for assign")

                                        #find the node in ifstmt list or else
                                        #idx = vpar.ifblks.index(vno)

                                        # is it a else block?
                                        if vno == vpar.elseblk:
                                            # Needs to check whether all
                                            # the ifblks are false so the else
                                            # is valid.
                                            for cond, ifblk in vpar.ifblks:
                                                # Using the right scope? Not
                                                # sure. If fix here change the
                                                # other one below as well.
                                                rescond = cond.execute(scope)
                                                # if any of the if is true, then
                                                # the else is not valid
                                                if rescond:
                                                    validass = False
                                                    break
                                                #endif
                                            #endfor

                                            # Found any of the if was true,
                                            # the else is not executed and
                                            # the assignment node that child of
                                            # this else will never be executed,
                                            # so break the pathnodes loop as
                                            # well.
                                            if not validass:
                                                break
                                        else:
                                            # get the list of blks since it is a
                                            # tuple
                                            ifblks = [b for c, b in vpar.ifblks]

                                            # it is a if block
                                            try:
                                                idx = ifblks.index(vno)
                                            except Exception as e:
                                                log.error("It should be in the"
                                                        " if stmt! Weird!")
                                                raise
                                            #endtry
                                            cond, ifblk = vpar.ifblks[idx]

                                            #Which scope to use? This one may
                                            #lack information. Maybe invoke
                                            #findScopeIdNew with its own scope.
                                            rescond = cond.execute(scope)
                                            if not rescond:
                                                #log.debug("cond not valid!")
                                                #if any conditional is not valid, stop
                                                validass = False
                                                break
                                            #endif
                                        #endif
                                    #endif
                                #endfor
                                if validass:
                                    value = node.rvalue
                                #endif
                            #endif
                        #endfor
                    else:
                        value = visitor.values[-1][1].rvalue
                        if value.unqid > expr_id.unqid:
                            # Thiago (01 Nov 2019) i am assuming here that: if the
                            # unqid of the expression is bigger than of the
                            # variable (expr_id), it means that it happens after and
                            # should not be used. Trying to fix a = a + 1 when using
                            # optimizer. Needs fix. Instead of getting the last of
                            # the list get the last one that has an smaller unqid.
                            value = []
                        #print "value id: ", value.unqid
                    #endif
                else:
                    value = []
            else:
                #higher scope
                value = scope[varname]
                #print "  findScopeIdPerm last scope", value

            if value:
                # Needs a deep copy in case of replace. Do not want to change the
                # original Locus AST
                #print "findScopeIdNew 1"
                cpvalue = copy.deepcopy(value)
                #print "***",cpvalue
                #cpvalue.show()
                if isinstance(cpvalue, ListMaker):
                    ressubexpr = cpvalue
                elif isinstance(cpvalue, SeqCall):
                   #print "findScopeIdPerm %%%%%%"
                    if isinstance(cpvalue.min, ID):
                        scope[cpvalue.min.name] = findScopeIdNew(cpvalue.min, scope)
                    if isinstance(cpvalue.max, ID):
                        tmp = findScopeIdNew(cpvalue.max, scope)
                       #print "##&##& findScopeIdPerm", tmp, type(tmp)
                        scope[cpvalue.max.name] = tmp
                    if isinstance(cpvalue.step, ID):
                        scope[cpvalue.step.name] = findScopeIdNew(cpvalue.step, scope)
                    #print "Seqcall", value, value.max, type(value.max)
                    #print "_%_%_",scope
                    ressubexpr = cpvalue.execute(scope)
                elif isinstance(cpvalue, ID):
                    #print "What to do here?", value, type(value)
                    #print "id...", cpvalue
                    ressubexpr = findScopeIdNew(cpvalue, scope)
                    _assignID(cpvalue, ressubexpr, scope)
                elif isinstance(cpvalue,Constant):
                    #print "constant...",cpvalue
                    ressubexpr = cpvalue
                    _assignID(ID(varname), ressubexpr, scope)
                elif isinstance(cpvalue, BinaryOp):
                    #print "binaryop ... l ",cpvalue.left," r ",cpvalue.right
                    #if isinstance(cpvalue.left, ID):
                    #    scope[cpvalue.left.name] = findScopeIdNew(cpvalue.left, scope)
                    #if isinstance(cpvalue.right, ID):
                    #    scope[cpvalue.right.name] = findScopeIdNew(cpvalue.right, scope)
                    resleft  = findScopeIdNew(cpvalue.left, scope)
                    #print "resleft = ",resleft
                    resright = findScopeIdNew(cpvalue.right, scope)
                    #print "resright = ", resright

                    ressubexpr = cpvalue.execute(scope)
                    _assignID(ID(varname), ressubexpr, scope)
                else:
                    raise RuntimeError("What to do here? node value {}".format(type(cpvalue)))

                #print "  findScopeIdPerm", ressubexpr
                break
            else:
                scope = scope.parent
    else:
        if expr_id.children():
            for info, termo in expr_id.children(): 
                #print "Found ", info
                ressubexpr = findScopeIdNew(termo, scope)
                #print "Vamama:",termo, ressubexpr

        #print "exper_id my friend:", expr_id, type(expr_id)
        ressubexpr = expr_id.execute(scope)

 
    #endif

#    print "findScopeId end:", expr_id
    return ressubexpr

##########################################
##########################################

class DeadCodeElimination(object):
    """This only works for some cases where definitions are unique. """

    def __init__(self, astnode):
        self.astnode = astnode

    def execute(self):
        # Find IfStmt
        visitor = GenericVisitorWScope(IfStmt)
        visitor.visit(self.astnode)

        # Find IDs in the IfStmt.cond
        for n_pa_if, n_if, n_if_scope in visitor.values:

            #print "Checking If",n_if.id
            delifblks = []
            # go on each if block, each IfStmt contains 1 or more if blocks and an 0 or 1 else block.
            for ind, (cond, blk) in enumerate(n_if.ifblks):
                visID = GenericVisitor(ID)
                #visID.visit(n_if.cond)
                visID.visit(cond)

                # Check if IDs  are the in the IfStmt scope
                # and if yes find last write.
                # Since it is in the scope it will return one write at least.
                for n_pa_id, n_id in visID.values:
                    #print "Checking ID",n_if.id, n_id.name
                    last_writes = {}
                   # if n_id.name in n_if_scope:
                    visAss = GenericVisitorCond(AssignStmt, None,
                               cond=lambda n: True if n.lvalue.name == n_id.name else False)
                    #visAss.visit(n_pa_if)
                    visAss.visit(self.astnode)

                    # go throught the assignments found, the order matter
                    for n_pa_ass, n_ass in visAss.values:
                        #print "Checking Ass",n_ass.id
                        last_writes[n_id.name] = n_ass.rvalue

                    #print "last_writes",last_writes
                    if n_id.name in last_writes:
                        newvalue = last_writes[n_id.name]
                        #print "Newvalue"
                        if isinstance(newvalue, Constant):
                            #print "Replacing", type(n_pa_id), "newvalue", newvalue
                            # when variable is alone in the cond its parent is None
                            if n_pa_id is None:
                                #n_if.cond = newvalue
                                cond = newvalue
                            else:
                                n_pa_id.replace(n_id, newvalue)
                #endfor

                # Test cond and see if can be resolved. If yes and cond means false, remove it!
                #print "Cond"
                #n_if.cond.show()
                #ret = n_if.cond.execute(n_if_scope)
                ret = cond.execute(n_if_scope)
                #print "# UOW $$$", ret, type(ret)
                if ret == Constant(bool, False) or not ret:
                    #n_pa_if.replace(n_if, Constant(NoneType, None))
                    #log.info("ind {} to be removed".format(ind))
                    delifblks.append(ind)
                #endif
            #endfor

            #log.info("delifblks {}".format(delifblks))
            # remove the if blocks found as false. Needs to be sorted so indice removal start from the end.
            for ind in sorted(delifblks,reverse=True):
                # Eliminate the if statment
                del n_if.ifblks[ind]
                log.info("Dead code on if block: {} ind: {}.".format(n_if.unqid, ind))

            # needs to fix the code in case all if blocks were removed and there is an else
            if len(n_if.ifblks) == 0:      
                if n_if.elseblk is not None:
                    log.info("No ifblks, so else became a block outside of if.")
                    n_pa_if.replace(n_if, n_if.elseblk)
                else:
                    log.info("The whole IfStmt replaced by None (all ifblks removed and no else).")
                    n_pa_if.replace(n_if, Constant(type(None), None))
                #endif
            #endif
        #endfor
    #endef

##########################################


class DeadCodeEliminationRobust(object):
    """This tries to be more robust by trying to deal with multiple definitions. """

    def __init__(self, astnode):
        self.astnode = astnode

    def execute(self):
        # Find IfStmts
        visitor = GenericVisitorWScope(IfStmt)
        visitor.visit(self.astnode)

        # Go though the ifs and remove the ones that are
        # resolved as False in the IfStmt.cond
        # Doing it in reverse, so the inner if are removed first,
        # and hopefully avoiding issues.
        for n_pa_if, n_if, n_if_scope in visitor.values[::-1]:

            # loop through the ifblks, and if they are not true
            # remove them.
            delifblks = []
            for i, cond, ifblk in enumerate(n_if.ifblks):
                #rescond = cond.execute(n_if_scope)
                rescond = findScopeIdNew(cond, n_if_scope)
                if not rescond:
                    delifblks.append(i)
                #endif
            #endfor

            # if there is an else and all ifblks were removed
            # replace the ifblk and put elseblk and child of the
            # parente blk.
            if n_if.elseblk is not None and \
                len(delifblks) == len(n_if.ifblks):

                # get the position of the ifstmt in its
                # parent block.
                try:
                    idx = n_pa_if.index(n_if)
                except Exception as e:
                    log.error("If block should be in parent block! Weird!")
                    raise
                #endtry

                # lift the else block to that position.
                n_pa_if.replace(n_if, n_if.elseblk)
            else:
                # remove false blocks
                for idx in delifblks:
                    del n_if.ifblk[idx]
            #endif
        #endfor
    #enddef


#endclass

##########################################

# Def Use chain

#class BlockDefUse(object):
#    """DefUse per block Scope"""
#    def __init__(self, parentdefuse=None, scope=None):
#        # combine each write access with each read access (but NOT the other way round)
#        self.blockdefuse = {} # [var name in str][read access] = last write
#        self.parentdefuse = scope # defuse pointer to the parent block defuse
#        self.scope = parentdefuse # scope it refers to
#        self.last_write = {}
#
#class DefUseVisitor(NodeVisitor):
#
#    def __init__(self, rootdefuse, curdefuse=None):
#        self.root_defuse = rootdefuse # dict of the def use for each block
#        self.current_defuse = curdefuse
#        #self.current_parent_scope = None
#        self.current_parent_defuse = None
#
#    def generic_visit(self, node):
#        if isinstance(node, Block):
#           defuse = BlockDefUse(self.current_defuse,block.scope)
#           self.current_parent_defuse = self.current_defuse
#           self.current_defuse = defuse
#
#        elif isinstance(node, ID):
#            # This is read access!
#            if node.name not in self.current_defuse:
#                self.current_defuse.blockdefuse[node.name] = {}
#
#            if node.name in self.current_defuse.last_write:
#                self.current_defuse[node.name][node.id] = self.current_defuse.last_write[node.name]
#            else:
#                self.current_defuse[node.name][node.id] = "UNDEF"
#
#        oldparent = self.current_parent
#        self.current_parent = node
#        for c in node:
#            if isinstance(c, AssignStmt):
#                if isinstance(c.left, ID):
#                    # This is an write!
#                    self.current_defuse.last_write[c.left.name] = c.right
#            else:
#                self.visit(c)
#        self.current_parent = oldparent


######
######
######
# Return the value of the an expression. if the expression contains any variable it finds the last
# assingment. It is not robust to check for data-flow values.



