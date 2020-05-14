'''
@author: thiago
'''
import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.backend.gencache import GenCache 

class CallMethodEigen(AbstractOptTool):

    def __init__(self):
        pass


    class BaseEigen(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'buffer': str, 'mS': str, 'mE': str }

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "CallMethodEigen"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                #nS, nE = params.get('nS'), params.get('nE')
                ldz = params.get('ldz')
                #res = params.get('outMat')
                inline= params.get('inline', False)
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = ""
                if inline:
                    line += "#pragma forceinline\n"
                #
                #line += cls._CALLSTR + "(" + str(mS) + ", " + str(mE) +\
                #                     ", " + str(nS) + ", " + str(nE) +\
                #                     ", N, K, A, B, "+str(res)+");\n"
                mlen = mE-mS
                # the leafs need to call this!
                line += f"fillIndxq(&indxq[{mS}],{mlen});\n"
                line += cls._CALLSTR + "(&D["+str(mS)+"], &Z["+str(((mS*ldz)+mS))+"], &E["+str(mS)+"], "+\
                                     str(mlen)+", ldz);\n";
                buf.write(line)

            return srccode
        #enddef
    ####

    class QRTD(BaseEigen):
        _CALLSTR = "QRTD"
    ####

    class Bisection(BaseEigen):
        _CALLSTR = "Bisection"
    ####

    class DCProlog(BaseEigen):
        _CALLSTR = "DCProlog"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                #nS, nE = params.get('nS'), params.get('nE')
                ldz = params.get('ldz')
                #res = params.get('outMat')
                inline= params.get('inline', False)
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = ""
                if inline:
                    line += "#pragma forceinline\n"
                #
                #line += cls._CALLSTR + "(" + str(mS) + ", " + str(mE) +\
                #                     ", " + str(nS) + ", " + str(nE) +\
                #                     ", N, K, A, B, "+str(res)+");\n"
                mlen = mE-mS
                cutpnt = mS+(mlen//2)
                #line += cls._CALLSTR + "(&D["+mS+"], &Z["+((mS*ldz)+nS)+"], &E["+mS+"], "+
                                     #mlen+", "+ldzi+");\n";
                line += "{\n"
                line += f"  int cutpnt = {cutpnt};\n"
                line += f"  TYPE rho = E[cutpnt-1];\n"
                #line += f"  TYPE * q1;\n"
                #line += f"  TYPE * q2;\n"
                line += f"  D[cutpnt-1] = D[cutpnt-1] - fabs(rho);\n"
                line += f"  D[cutpnt]   = D[cutpnt]   - fabs(rho);\n"
                buf.write(line)

            return srccode
        #enddef
    ####

    class DCEpilog(BaseEigen):
        _CALLSTR = "DCEpilog"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                mS, mE = params.get('mS'), params.get('mE')
                #nS, nE = params.get('nS'), params.get('nE')
                ldz = params.get('ldz')
                #res = params.get('outMat')
                inline= params.get('inline', False)
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                line = ""
                if inline:
                    line += "#pragma forceinline\n"
                #
                #line += cls._CALLSTR + "(" + str(mS) + ", " + str(mE) +\
                #                     ", " + str(nS) + ", " + str(nE) +\
                #                     ", N, K, A, B, "+str(res)+");\n"
                mlen = mE-mS
                n1 = mlen//2
                n2 = mlen-n1
                #line += cls._CALLSTR + "(&D["+mS+"], &Z["+((mS*ldz)+nS)+"], &E["+mS+"], "+
                                     #mlen+", "+ldzi+");\n";
                line += f"  TYPE * workDC = new TYPE[{mlen*mlen}+4*{mlen}];\n"
                line += f"  if(int ret = ComputeEig(&D[{mS}], &Z[{(mS*ldz)+mS}], workDC, &indxq[{mS}], rho, {n1}, {n2}, ldz)){{\n"
                #line += f"  if(int ret = ComputeEig(D, Z, workDC, q1, q2, rho, cutpnt, n-cutpnt, ldz)){{\n"
                line += f"     cerr << \"[Error] ComputeEig {mS}-{mE} failed! ret error \" << ret << endl;\n"
                line += f"     return ret;\n"
                line += f"  }}\n"
                line += f"  delete [] workDC;\n"
                #line += f"  delete [] tmp;\n"
                line += "}\n"
                buf.write(line)

            return srccode
        #enddef
    ####


####
