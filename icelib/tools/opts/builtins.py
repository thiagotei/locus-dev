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

        def apply(self, srccode, orighashes, params, regiongoalname, args, combid, optid):
            """ Apply the current opt using the params on the code region with
            the name regiongoal. """
            log.debug("start {}".format(params))

            newbuffer = readBuffer(params['source'])

            # Find the hash
            stripebuf, alt_hashkey = GenCache.striphashkey(newbuffer, srccode.filetype)

#            srccode.replaceCodeRegion(regiongoalname, stripebuf, hashkey)

            for ind, coreg in enumerate(srccode.annotated()):
                if coreg.label == regiongoalname:
                    label_orighash = orighashes[ind][0]
                    coreg_hashkey  = orighashes[ind][1]
                    if coreg.label != label_orighash:
                        raise RuntimeError("Labels of the orighash and coreg are "
                                " different. {} != {}.".format(label_orighash, coreg.label))
                    #endif

                    if coreg_hashkey == alt_hashkey:
                        srccode.replaceCodeRegion(coreg, stripebuf)
                    else:
                        raise RuntimeError("Hash keys do not match label: {}\nsourcecode: "
                                        "{}\naltdesc: {}\n".format(tgtpragmalbl, coreg.hashkey, hashkey))
                    #endif
                #endif
            #endfor
            return srccode
