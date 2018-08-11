'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys


from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.frontend.srccode.cparser.sourcecode import ForLoopDepthVisitor,ListInnerLoopsVisitor,\
        IsPerfectLoopNest
from icelib.frontend.srccode.cparser.sourcecode \
        import SourceCode as SourceCodeCparser
from icelib.frontend.optlang.locus.locusast import Constant

log = logging.getLogger("Query")

class Query(AbstractOptTool):

    class LoopNestInfo(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "Query"

        @staticmethod
        def getOptName():
            return "LoopNestInfo"

        # Look for the 1st code region!
        def apply(self, srccode, params, regiongoalname, args, combid, optid):

            if not isinstance(srccode, SourceCodeCparser):
                raise NotImplementedError("Cannot use ref version without a proper parsers!")

            #FIXME: this loop should not exist. It should receive the code region..
            # get the code region to start the visit
            for cr in srccode:
                if cr.label == regiongoalname:
                    lv = ForLoopDepthVisitor()
                    lv.visit(cr.startnode)
                    #print "loop depth",lv.ldepth
                    return Constant(int,lv.ldepth)

    class IsPerfectLoopNest(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "Query"

        @staticmethod
        def getOptName():
            return "IsPerfectLoopNest"

        # Look for the 1st code region!
        def apply(self, srccode, params, regiongoalname, args, combid, optid):

            if not isinstance(srccode, SourceCodeCparser):
                raise NotImplementedError("Cannot use ref version without a proper parsers!")

            # get the code region to start the visit
            #FIXME: this loop should not exist. It should receive the code region..
            for cr in srccode:
                if cr.label == regiongoalname:
                    lv = IsPerfectLoopNest()
                    ret = lv.visit(cr.startnode)
                    log.debug("IsPerfectLoopNest returns {}.".format(ret))
                    return Constant(bool, ret)

    class ListInnerLoops(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "Query"

        @staticmethod
        def getOptName():
            return "ListInnerLoops"

        # Look for the 1st code region!
        def apply(self, srccode, params, regiongoalname, args, combid, optid):

            if not isinstance(srccode, SourceCodeCparser):
                raise NotImplementedError("Cannot use ref version without a proper parsers!")

            # get the code region to start the visit
            #FIXME: this loop should not exist. It should receive the code region..
            for cr in srccode:
                if cr.label == regiongoalname:
                    lv = ListInnerLoopsVisitor()
                    lv.visit(cr.startnode)
                    #print lv.innerloops
                    #for inn in lv.innerloops:
                    #    if inn[1]:
                            #inn[1].show()
                    #        print "=============="
                    #srccode.ast.show()
                    #print "type apply",type(lv.innerloops)
                    #retlist = [(cr,lp)  for lp in lv.innerloops]
                    return cr, lv.innerloops 

