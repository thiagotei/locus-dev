'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys


from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.frontend.srccode.cparser.sourcecode import ForLoopDepthVisitor,ListInnerLoopsVisitor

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
            # get the code region to start the visit
            for cr in srccode:
                if cr.label == regiongoalname:
                    lv = ForLoopDepthVisitor()
                    lv.visit(cr.startnode)
                    #print "loop depth",lv.ldepth
                    return lv.ldepth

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
            return "LoopNestInfo"

        # Look for the 1st code region!
        def apply(self, srccode, params, regiongoalname, args, combid, optid):
            # get the code region to start the visit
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
                    return lv.innerloops

