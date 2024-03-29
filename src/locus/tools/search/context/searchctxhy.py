'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

from icelib.tools.search.handlers.defaulthandlers import PrebuildHandler,\
        BuildHandler, EvalHandler, CheckHandler, ResultHandler

from icelib.tools.search.context.searchctx import SearchCTX 

class SearchCtxHY(SearchCTX):

    def __init__(self, iceargs, 
                       parsedsrcfiles=None,
                       optuni=None,
                       prebuildhandler=PrebuildHandler,
                       buildhandler=BuildHandler,
                       evalhandler=EvalHandler,
                       checkhandler=CheckHandler,
                       resulthandler=ResultHandler):

        super(SearchCtxHY, self).__init__(iceargs, 
                       parsedsrcfiles=None,
                       optuni=None,
                       prebuildhandler=PrebuildHandler,
                       buildhandler=buildhandler,
                       evalhandler=evalhandler,
                       checkhandler=checkhandler,
                       resulthandler=resulthandler)

        # Total cfgs suggested avoided to be executed again
        self.cfgsrepeated  = 0
        # Search nodes pruned
        self.searchnodesPr = None
        self.ntests = self.iceargs.ntests
    #enddef

