'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean
from icelib.util.misc import readBuffer

log = logging.getLogger("Bultins")

class Bultins(AbstractOptTool):

    def __init__(self):
        pass

    class Altdesc(AbstractOptToolOpt):

        def __init__(self):
            log.debug("Altdesc")

        @staticmethod
        def getToolName():
            return "Bultins"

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

            srccode.replaceCodeRegion(regiongoalname, readBuffer(params['source']))

            return srccode
