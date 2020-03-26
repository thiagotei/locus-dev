'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.backend.gencache import GenCache 
#from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
#Permutation, Boolean, Enum
#from icelib.frontend.srccode.regex.coderegionannot import CodeRegionAnnot
#from icelib.util.misc import readBuffer
#from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX

log = logging.getLogger("callmethod")

class CallMethod(AbstractOptTool):

    def __init__(self):
        pass

    class BaseSorting(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'begin': str, 'end' : str, 'buffer': str }

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "CallMethod"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                beginv = params.get('begin')
                endv = params.get('end')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = cls._CALLSTR + "(" + str(beginv) + "," + str(endv) + "- 1, &inp[0]);\n"
                buf.write(line)

            return srccode
        #enddef

    class SelectionSort(BaseSorting):
        _CALLSTR = "selectionsort"

    class InsertionSort(BaseSorting):
        _CALLSTR = "insertionsort"

    class QuickSort(BaseSorting):
        _CALLSTR = "quicksort"

    class RadixSort(BaseSorting):
        _CALLSTR = "radixsort"

    class RadixSort16(BaseSorting):
        _CALLSTR = "radixsort16"

    class QKPivot(BaseSorting):
        _CALLSTR = "partitionPiv"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                beginv = params.get('begin')
                endv = params.get('end')
                pivot = params.get('pivot')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = cls._CALLSTR + "(&inp[0], " + str(beginv) + ", " + str(endv) + "-1, " +\
                        str(pivot) + ");\n"
                buf.write(line)

            return srccode
        #enddef

    class BubbleSort(BaseSorting):
        _CALLSTR = "bubblesort"

    class Merge(BaseSorting):
        _CALLSTR = "merge"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                beginv = params.get('begin')
                endv = params.get('end')
                pivot = params.get('pivot')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #pivot = str(((endv-beginv)/2)+beginv)
                line = cls._CALLSTR + "(" + str(beginv) + ", " + str(endv) + "-1, " +\
                        str(pivot) + ", &inp[0]);\n"
                buf.write(line)

            return srccode
        #enddef

    class CreateFile(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'buffer': str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "CallMethod"

        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'w') as buf:
                if orighashes:
                    for c, hex_v in orighashes:
                        if regiongoalname == c:
                            break
                        #endif
                    #endfor
                    hashline = GenCache.creathashsyntax(hex_v, srccode.filetype)
                    buf.write(hashline)
                else:
                    raise RuntimeError("Hashes are empty! Maybe because you have a C file." 
                                       "Hashes are not implemented for cparser.")
                #endif
            #endwith

            return srccode
        #enddef

    class BaseGemm(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'buffer': str, 'mS': str, 'mE': str, 
                    'nS': str, 'nE': str, 
                    'kS': str, 'kE': str }

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "CallMethod"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                nS, nE = params.get('nS'), params.get('nE')
                kS, kE = params.get('kS'), params.get('kE')
                res = params.get('outMat')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = cls._CALLSTR + "(" + str(mS) + ", " + str(mE) +\
                                     ", " + str(nS) + ", " + str(nE) +\
                                     ", " + str(kS) + ", " + str(kE) +\
                                     ", N, K, A, B, "+str(res)+");\n"
                buf.write(line)

            return srccode
        #enddef

    class GemmNaiveIJK(BaseGemm):
        _CALLSTR = "naiveIJK"

    class GemmNaiveIJKRegTile4(BaseGemm):
        _CALLSTR = "naiveIJKRegTile4"

    class GemmNaiveIJKRegTile8(BaseGemm):
        _CALLSTR = "naiveIJKRegTile8"

    class GemmNaiveIKJ(BaseGemm):
        _CALLSTR = "naiveIKJ"

    class GemmNaiveIKJUnr4(BaseGemm):
        _CALLSTR = "naiveIKJUnr4"

    class GemmNaiveIKJRegTile4(BaseGemm):
        _CALLSTR = "naiveIKJRegTile4"

    class GemmNaiveIKJRegTile8(BaseGemm):
        _CALLSTR = "naiveIKJRegTile8"

    class GemmNaiveIKJRegTile4Unr4(BaseGemm):
        _CALLSTR = "naiveIKJRegTile4Unr4"

    class GemmNaiveIKJRegTile8Unr4(BaseGemm):
        _CALLSTR = "naiveIKJRegTile8Unr4"

    class CreateTmpArray(BaseGemm):
        _suffix = 1

        @staticmethod
        def getParams():
            return {'mS': str, 'mE': str, 
                    'nS': str, 'nE': str}

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                nS, nE = params.get('nS'), params.get('nE')
                tmpname = params.get('tmpname')

            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #tmpname = "tmpC"+csl._suffix
                #csl._suffix += 1
                #line = "double * "+tmpname+" = (double *) malloc (("+ str(mE) +" - "+ str(mS) +\
                #                     ") * ("+ str(nE) +" - "+ str(nS) +") * sizeof(double));")
                line = "MATTYPE "+tmpname+" = allocaTmp("+\
                        str(mS)+","+str(mE)+","+str(nS)+","+str(nE)+");\n"

                buf.write(line)

            return srccode
       #enddef

    class DestroyTmpArray(BaseGemm):
        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                tmpname = params.get('tmpname')

            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #tmpname = "tmpC"+csl._suffix
                #csl._suffix += 1
                line = "free("+tmpname+");\n"

                buf.write(line)

            return srccode
       #enddef

    class MatrixAdd(BaseGemm):
        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                nS, nE = params.get('nS'), params.get('nE')
                tmpname = params.get('tmpname')
                res = params.get('outMat')

            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #tmpname = "tmpC"+csl._suffix
                #csl._suffix += 1
                line = "MatrixAdd" + "(" + str(mS) + ", " + str(mE) +\
                                     ", " + str(nS) + ", " + str(nE) +\
                                     ", N, "+res+", "+str(tmpname)+");\n"

                buf.write(line)

            return srccode
       #enddef

