'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean
from icelib.util.misc import readBuffer
from icelib.backend.gencache import GenCache

log = logging.getLogger("Builtins")

class Builtins(AbstractOptTool):

    def __init__(self):
        pass

    class Altdesc(AbstractOptToolOpt):

        def __init__(self):
            log.debug("Altdesc")

        @staticmethod
        def getToolName():
            return "Builtins"

        @staticmethod
        def getOptName():
            return "Altdesc"

        @staticmethod
        def getParams():
            return {'source' : str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        def apply(self, srccode, params, regiongoalname, args, combid, optid):
            """ Apply the current opt using the params on the code region with
            the name regiongoal. """
            log.debug("start {}".format(params))

            newbuffer = readBuffer(params['source'])

            # Find the hash
            stripebuf, hashkey = GenCache.striphashkey(newbuffer, srccode.filetype)

            srccode.replaceCodeRegion(regiongoalname, stripebuf, hashkey)

            return srccode
