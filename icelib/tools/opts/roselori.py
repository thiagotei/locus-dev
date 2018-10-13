'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy, os

from icelib.optspace.parameters import Integer, PowerOfTwo
from opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.frontend.optlang.locus.locusast import ListMaker
from roseuiuc import RoseUiuc

log = logging.getLogger("RoseLori")

class RoseLori(RoseUiuc):

    tool_dir = "roselori"

    def __init__(self):
#        AbstractOptTool.__init__(self, "RoseLori")
        #log.debug("RoseLori init")
        pass

    class RoseLoriClassBase(RoseUiuc.RoseClassBaseFactor):

        @staticmethod
        def toolPath(name):
            return RoseLori.toolPath(name)

    @staticmethod
    def toolPath(name):
        reltoolspath = os.path.dirname(__file__)+"/"+RoseLori.tool_dir+"/"+name+"/"+name
        abstoolpath = os.path.abspath(reltoolspath)
        return abstoolpath

    class Distribute(AbstractOptToolOpt):
        _PRAGMA = "uiuc_loridistribute"

        def __init__(self):
            #log.debug("LoriDistribute")
            pass

        @staticmethod
        def getParams():
            return {'loop': int}

        @staticmethod
        def getSearchParams():
            # The param order should come as string but the search is
            # used as boolean.
         #   return {'loop': int}
            return {}
            #return {'order': Integer, 'type': [Permutation]}

        @staticmethod
        def getSearchTypes():
            #return {'order': [Boolean]}
            return {}

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combind, optid):
            log.debug("start")

            try:
                praginfo = self._PRAGMA + " " + params.get('loop')
            except KeyError, e:
                log.error("Could not find the info required. {}".format(e))

            newsrccode = RoseUiuc.transform(srccode, praginfo, regiongoalname,\
                    combind, optid, cls.__name__,\
                    RoseLori.toolPath('loop'+getOptName()), args)

            return newsrccode

        @staticmethod
        def getOptName():
            return "LoriDistribute"

        @staticmethod
        def getToolName():
            return "RoseLori"

    class Interchange(AbstractOptToolOpt):
        _PRAGMA = "uiuc_loriinterchange"

        def __init__(self):
            log.debug("LoriInterchange")

        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            # The param order should come as string but the search is
            # used as boolean.
            return {'order': str}
            #return {'order': Integer, 'type': [Permutation]}

        @staticmethod
        def getSearchTypes():
            return {'order': [Boolean]}

        def apply(self, srccode, orighashes, params, regiongoalname, args, combind, optid):
            log.debug("start")

            try:
                order = params.get('order')
                #print order, type(order)
                if isinstance(order, list) or\
                    isinstance(order, ListMaker):
                    liststr = ",".join(map(str,order))
                elif isinstance(order, str):
                    liststr = order
                else:
                    raise RuntimeError("order in not recognizable format.")
                praginfo = self._PRAGMA + " " + liststr
            except KeyError, e:
                log.error("Could not find the info required. {}".format(e))

            newsrccode = RoseUiuc.transform(srccode, praginfo, regiongoalname,\
                    combind, optid, self.__class__.__name__,\
                    RoseLori.toolPath('loop'+self.getOptName()), args)

            return newsrccode

        @staticmethod
        def getToolName():
            return "RoseLori"

        @staticmethod
        def getOptName():
            return "LoriInterchange"

    class Tiling(RoseLoriClassBase):
        _PRAGMA = "uiuc_loritiling"

        def __init__(self):
            log.debug("{}".format(self.__class__.__name__))
            super(RoseLori.Tiling, self).__init__()

        @staticmethod
        def getOptName():
            return "LoriTiling"

    class UnrollAndJam(RoseLoriClassBase):
        _PRAGMA = "uiuc_loriunrollandjam"

        def __init__(self):
            log.debug("{}".format(self.__class__.__name__))
            super(RoseLori.UnrollAndJam, self).__init__()

        @staticmethod
        def getOptName():
            return "LoriUnrollAndJam"

    class Unroll(AbstractOptToolOpt):
        _PRAGMA = "uiuc_loriunroll"

        def __init__(self):
            log.debug("LoriUnroll")

        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            # The param order should come as string but the search is
            # used as boolean.
            return {'factor': int}
            #return {'order': Integer, 'type': [Permutation]}

        @staticmethod
        def getSearchTypes():
            #return {'order': [Boolean]}
            return {'factor': [Integer, PowerOfTwo]}

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combind, optid):
            log.debug("start")

            try:
                praginfo = cls._PRAGMA + " " + params.get('factor')
            except KeyError, e:
                log.error("Could not find the info required. {}".format(e))

            newsrccode = RoseUiuc.transform(srccode, praginfo, regiongoalname,\
                    combind, optid, cls.__name__,\
                    RoseLori.toolPath('loop'+getOptName()), args)

            return newsrccode

        @staticmethod
        def getOptName():
            return "LoriUnroll"

        @staticmethod
        def getToolName():
            return "RoseLori"

