'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys


from icelib.frontend.srccode.cparser.sourcecode import ForLoopDepthVisitor

log = logging.getLogger("System")

class System(AbstractOptTool):

    class LoopNestInfo(AbstractOptToolOpt):

        def apply(self, srccode, params, regiongoalname, args, combid, optid):
            # get the code region to start the visit
            lv = ForLoopDepthVisitor(oldlabel)
            lv.visit(self.ast)
