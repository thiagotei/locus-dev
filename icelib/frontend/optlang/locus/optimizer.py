'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging, copy

from icelib.frontend.optlang.locus.locusast import ID, Constant, AssignStmt, \
SearchEnum, SearchPowerOfTwo, Scope
#from icelib.frontend.optlang.locus.locusvisitor import GenericVisitorWScope
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor, GenericVisitorCond

log = logging.getLogger("LocusOptimizer")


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
#    if isinstance(expr, Constant):
#        retval = expr
#    else:
##        # find the expr to get its scope
##        visitor = GenericVisitorWScope(expr)
##        visitor.visit(ent)
##        dictid = {n.id:(p,n, s) for p,n,s in visitor.values}

##        print dictid

    myexpr = copy.deepcopy(expr)
    retval = findFuncVal(myexpr, scope, func)

        # execute expr with max values of each var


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
        #resexpr = expr.execute(currscope)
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
