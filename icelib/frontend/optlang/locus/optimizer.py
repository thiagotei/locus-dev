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

    log.info("start")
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
    print "findFuncVal start:", expr
#    currscope = Scope()

    if expr.children():
        for info, termo in expr.children(): 
            term_old = termo
            if isinstance(termo, ID):
                #currscope[term] = findScopeId(term, exprscope, func)
                term_old = findScopeId(termo, exprscope, func)
                print "  findFuncVal term ID", term_old

            if isinstance(term_old, SearchPowerOfTwo):
                if func == max:
                    term_new = findFuncVal(term_old.rangeexpr.max, exprscope, func)
                elif func == min:
                    term_new = findFuncVal(term_old.rangeexpr.min, exprscope, func)
                else:
                    raise RuntimeError("optmizer/findFuncVal func not recognized")

                print "  findFuncVal SearchPO2 ->", term_new

            elif isinstance(term_old, SearchEnum):
                reslist = []
                for enumv in term_old.values:
                    reslist.append(findFuncVal(enumv, exprscope, func))
                term_new = func(reslist, key=lambda x: x.value)
                print "  findFuncVal/reslist SearchEnum ->", term_new 

            else:
                term_new = term_old
#                term_new = findFuncVal(term_old, exprscope, func)
                print "  findFuncVal Else ->",term_new

            if termo != term_new:
                print "  findFuncVal replace:", termo," by ", term_new
                expr.replace(termo, term_new)

    if isinstance(expr, ID):
        print "  findFuncVal ID: ", expr
        #if the expr is a Var needs to check on the built scope.
        resexpr = findScopeId(expr, exprscope, func)
    else:
        print "  findFuncVal execute: ", expr
        # No vars on the expression
        #resexpr = expr.execute(currscope)
        resexpr = expr.execute(None)

    print "findFuncVal end:", resexpr
    return resexpr

def replaceSearchVals(expr, termo, exprscope, func):
    term_old = termo
    if isinstance(termo, ID):
        #currscope[term] = findScopeId(term, exprscope, func)
        term_old = findScopeId(termo, exprscope, func)
        print "  replaceSearchVals term ID", term_old

    if isinstance(term_old, SearchPowerOfTwo):
        if func == max:
            term_new = findFuncVal(term_old.rangeexpr.max, exprscope, func)
        elif func == min:
            term_new = findFuncVal(term_old.rangeexpr.min, exprscope, func)
        else:
            raise RuntimeError("optmizer/replaceSearchVals func not recognized")

        print "  replaceSearchVals SearchPO2 ->", term_new

    elif isinstance(term_old, SearchEnum):
        reslist = []
        for enumv in term_old.values:
            reslist.append(findFuncVal(enumv, exprscope, func))
        term_new = func(reslist, key=lambda x: x.value)
        print "  replaceSearchVals/reslist SearchEnum ->", term_new 

    else:
        term_new = term_old
#                term_new = findFuncVal(term_old, exprscope, func)
        print "  replaceSearchVals Else ->",term_new

    if termo != term_new:
        print "  replaceSearchVals replace:", termo," by ", term_new
        expr.replace(termo, term_new)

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

def findFuncValOld(expr, exprscope, func):
#    print "=== findFuncVal"
    # find all ID on the expr
    visitor = GenericVisitor(ID)
    visitor.visit(expr)
    dictid = {n.id:(p,n, None) for p,n in visitor.values}

    currscope = Scope()

#    print dictid
    # check if found any var on the expr. Otherwise just calc the value and
    # return it.
    if dictid:
        # get the val for each var on the expr
        for i,t in dictid.iteritems():
        #    findFuncVal(dictid[i][1].name,dictid[i], func, scope)

            scope = exprscope
            varname = t[1].name
    #        print "dictid/varname:", varname
            #get the last write on idval
            while scope != None:
                if scope.node:
                    visitor = GenericVisitorCond(AssignStmt, None,
                            cond=lambda n: True if n.lvalue.name == varname else False)
            #        print "Node ", scope.node 
                    visitor.visit(scope.node)
                    print "Cond", visitor.values
                    if visitor.values:
                        value = visitor.values[::-1][0][1].rvalue
                    else:
                        value = []
                else:
                    #higher scope
                    value = scope[varname]
           #         print "Higher Sc", value

                # get last assignment found for the scope
                if value:
#                    p,v = values[::-1][0]
                    print "value:",value, type(value)
                    if isinstance(value, Constant):
                        ressubexpr = value
                        print "findFuncVal/reslist Constant", ressubexpr
                    elif isinstance(value, SearchPowerOfTwo):
                        if func == max:
                            ressubexpr = findFuncVal(value.rangeexpr.max, scope, func)
                        elif func == min:
                            ressubexpr = findFuncVal(value.rangeexpr.min, scope, func)
                        else:
                            raise ValueError()
                        print "findFuncVal/reslist SearchPowerOfTwo", ressubexpr
                    elif isinstance(value, SearchEnum):
                        reslist = []
                        for enumv in value.values:
                            reslist.append(findFuncVal(enumv, scope, func))
                        ressubexpr = func(reslist, key=lambda x: x.value)
                        print "findFuncVal/reslist SearchEnum", reslist, ressubexpr
                    else:
                        ressubexpr = findFuncVal(value, scope, func)
                        print "findFuncVal/reslist else:", ressubexpr, " expr:", value
                    print "value_2:", varname, ressubexpr
                    currscope[varname] = ressubexpr
                    break
                else:
                    scope = scope.parent
                #endif
            #endwhile
        #endfor
    #endif

    # Replace all searchable variables that at this point do not have vars
    # anymore and replace by their func value.
    myexpr = copy.deepcopy(expr)
    visitor = GenericVisitor(SearchEnum)
    visitor.visit(myexpr)
    for p, n in visitor.values:
        t = func(n.values)
        p.replace(n, t)

    visitor = GenericVisitor(SearchPowerOfTwo)
    visitor.visit(myexpr)
    for p, n in visitor.values:
        if func == max:
            t = n.rangeexpr.max
        elif func == min:
            t = n.rangeexpr.min
        else:
            raise ValueError()
        p.replace(n, t)

    if isinstance(expr, ID):
        #if the expr is a Var needs to check on the built scope.
        resexpr = currscope[myexpr.name]
    else:
        # No vars on the expression
        resexpr = myexpr.execute(currscope)
#    print "=== expr:", expr, "resepxr:", resexpr
    return resexpr
#    return expr.execute(currscope)

