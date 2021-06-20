'''

@author: thiago
'''

import logging, sys, os
import argparse
from datetime import datetime

argparser = argparse.ArgumentParser(add_help=False,
                                    parents=[absstparser])

logice = logging.getLogger(__name__)

class ExhaustiveTool(AbstractSearchTool):
    """ Exhaustive search driver. """

    def __init__(self, 
            iceargs,
            searchctx=SearchCtxOT,
            prebuildhandler=PrebuildHandler,
            buildhandler=BuildHandler,
            evalhandler=EvalHandler,
            checkhandler=CheckHandler,
            resulthandler=LocusDBResultHandler):

        self.ctx = searchctx(iceargs,
                               None,
                               None,
                               prebuildhandler,
                               buildhandler,
                               evalhandler,
                               checkhandler,
                               resulthandler) 

        AbstractSearchTool.__init__(self, "Exhaustive")

        exlistargs = []

        if self.ctx.iceargs.ntests:
            logice.info("Max number of tests: {}".format(self.ctx.iceargs.ntests))
        #endif

        if self.ctx.iceargs.stop_after:
            logice.info("Stop search after {} minutes.".format(self.ctx.iceargs.stop_after))
        else:
            logice.info("No time limit for the search.".format())
        #endif

        if self.ctx.ntests > totalspace or self.ctx.ntests == 0:
            self.ctx.ntests = max(totalspace, 1)
            logice.warning("Number of tests updated to {}.".format(self.ctx.ntests))
        #endif

    #enddef

    @staticmethod
    def _buildSearchNodes(ent, searchnodes):
         for ty in OrBlock, OptionalStmt,\
                OrStmt, SearchEnum,\
                SearchPerm, \
                SearchPowerOfTwo:

            visitor = GenericVisitorWScope(ty)
            visitor.visit(ent)
            dictid = {n.unqid:(p,n,s) for p,n,s in visitor.values}
            searchnodes.update(dictid)
        #endfor ty
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        logice.debug("start")
        self.ctx.optuni = copy.deepcopy(inpoptuni)
        self.ctx.parsedsrcfiles = parsedsrcfiles
        self.ctx.orighashes = orighashes

        self.ctx.revertsearch = {}
        self.ctx.searchnodes = {}

        if self.ctx.iceargs.equery:
            topblkinterpreter(self.ctx.optuni.topblk)
            loreprj.queryOpt(self.ctx.optuni, self.ctx.parsedsrcfiles, self.ctx.iceargs)
            logice.info("Queries information collected and replaced.")
        #endif

        if self.ctx.iceargs.exprec:
            searchbase.expandRecursion(self.ctx.optuni, self.ctx.iceargs)
        #endif

        # Global scope added to the search space.
        ExhaustiveTool._buildSearchNodes(self.ctx.optuni.topblk, self.ctx.searchnodes)

        # Add each CodeReg to the search space.
        for name, ent in self.ctx.optuni.items():
            logice.debug("name: %s",name)
            ExhaustiveTool._buildSearchNodes(ent, self.ctx.searchnodes)
        #endfor optuni

        initseedcfg = {}

        for key, value in self.ctx.searchnodes.items():
            p, node, nscope = value
            paramkey = str(node.unqid)
            logice.debug("search vars: {} {}".format(paramkey, type(node)))

            if type(node) is OrBlock:
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    list(range(len(node.blocks)))))
                initvalue = node.initv

            elif type(node) is OptionalStmt:
                self.__manipulator.add_parameter(BooleanParameter(paramkey))
                initvalue = node.initv

            elif type(node) is OrStmt:
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    list(range(len(node.stmts)))))
                initvalue = node.initv

            elif type(node) is SearchEnum:
                #print "###Param###",node.values, type(node.values)
                self.__manipulator.add_parameter(EnumParameter(paramkey,
                    list(range(len(node.values)))))
                initvalue = node.initv

            elif type(node) is SearchPerm:
                #print "###Param###",node.set.values, type(node.set.values)
                # node.rangeexpr is a ListMaker type. It is comprise Constant types. 
                # need the conversion.
                currlist = node.set
                if isinstance(node.set, ID):
                    currlist = optimizer.getListPerm(node, nscope)
                #print "View 2", currlist.values, type(currlist.values)

                # Convert ListMaker type to regular list
                _li = [it.value for it in currlist.values]
                #print "SearchPerm",_li, type(_li)
                self.__manipulator.add_parameter(PermutationParameter(paramkey, _li))

                # Convert ListMaker type to regular list
                if node.initv == node.set:
                    _lh = _li
                else:
                    _lh = [it.value for it in node.initv.values]
                #
                initvalue = _lh

            elif type(node) is SearchPowerOfTwo:
                # traverse AST get the max of all paths and put that value
                # during execution it will be curbed.
                _min = optimizer.calcFuncExprVal(node, nscope, min)
                _max = optimizer.calcFuncExprVal(node, nscope, max)

                if _min.value < _max.value:
                    self.__manipulator.add_parameter(PowerOfTwoParameter(paramkey,
                        _min.value, _max.value))
                else:
                    t = Constant(int, _min.value)
                    p.replace(node, t)
                    logice.warning("SearchPowerOfTwo {} min: {} max: {} set to {}".format(
                                    paramkey, _min.value, _max.value, t.value))
                    self.__removenodes.append(key)
                #endif

                try:
                    initvalue = node.initv.value
                except AttributeError as e:
                    initvalue = _min.value
                #endtry

            elif type(node) is SearchInteger:
                _min = optimizer.calcFuncExprVal(node, nscope, min)
                _max = optimizer.calcFuncExprVal(node, nscope, max)

                if _min.value < _max.value:
                    self.__manipulator.add_parameter(IntegerParameter(paramkey,
                        _min.value, _max.value))
                else:
                    t = Constant(int, _min.value)
                    p.replace(node, t)
                    logice.warning("SearchInteger {} min: {} max: {} set to {}".format(paramkey, _min.value, _max.value, t.value))
                    self.__removenodes.append(key)
                #endif

                try:
                    initvalue = node.initv.value
                except AttributeError as e:
                    initvalue = _min.value
                #endtry

            else:
                logice.error("Could not find the correct type for the node {}"
                    "!".format(node))
            #endif

            initseedcfg[paramkey] = initvalue
        #endfor

        if self.__removenodes:
            for n_id in self.__removenodes:
                if n_id in self.ctx.searchnodes:
                    del self.ctx.searchnodes[n_id]
                else:
                    raise RuntimeError("The node {} should be in searchnodes! Weird!".format(n_id))
                ##
            ##
        ##

    #enddef

