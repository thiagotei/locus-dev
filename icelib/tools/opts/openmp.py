'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean, Enum
from icelib.frontend.srccode.annot.coderegionannot import CodeRegionAnnot
from icelib.util.misc import readBuffer
from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX

log = logging.getLogger("OpenMP")

class OpenMP(AbstractOptTool):

    def __init__(self):
        pass

    @staticmethod
    def genPragma(filetype, omptype, clauses):
        """ filetype:c, c++, fortran """
        """ omptype: for, parallel """
        """ clauses: given by user that omptypes can accept."""

        formclauses = clauses
#        for c in clauses.values():
#            formclauses = formclauses + " " + str(c)

        if filetype == ICE_CODEFILE_C or inputtype == ICE_CODEFILE_CXX:
            ret = "#pragma omp " + omptype + " " + formclauses + "\n"
        elif filetype == ICE_CODEFILE_F:
            ret = "!$OMP " + omptype + " " + formclauses + "\n"
        else:
            log.warn("filetype not recognized.")
            ret = ""

        return ret

    class OMPBase(AbstractOptToolOpt):

        @staticmethod
        def getParams():
            return {'clauses' : str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def addPragma(cls, srccode, params, regiongoalname):
            newsrccode = copy.deepcopy(srccode)

            addpragmabefore = []
            for coreg in newsrccode:
                if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
                    # Add the pragmas before the code regions.
                    addpragmabefore.append(coreg)

            for coreg in addpragmabefore:
                pragma = OpenMP.genPragma(srccode.filetype, cls._OMPTYPE, params)
                newcoreg = CodeRegionAnnot(pragma, False, None, 0, None )
                newsrccode.addBeforeCodeRegion(newcoreg, coreg)
                coreg.printannot = False # Do not print the ICE annotation

            return newsrccode

        @classmethod
        def getToolName(cls):
            return "OpenMP"

    class OMPFor(OMPBase):
        _OMPTYPE = "parallel for"

        @staticmethod
        def getSearchParams():
            return {'schedule': ['static', 'dynamic', 'guided', 'runtime',
                'auto'], 'chunk': int}

        @staticmethod
        def getSearchTypes():
            return {'schedule' : Enum, 'chunk' : Integer}

        def apply(self, srccode, params, regiongoalname, args, combid, optid):
            log.debug("start {}".format(params))

            paramsstr = ""
            if 'schedule' in params and 'chunk' in params:
                paramsstr = "schedule("+params['schedule']+\
                        ","+str(params['chunk'])+")"
            elif 'schedule' in params:
                paramsstr = "schedule("+params['schedule']+")"

            newsrccode = self.addPragma(srccode, paramsstr, regiongoalname)

            return newsrccode

        @staticmethod
        def getOptName():
            return "OMPFor"

    class OMPParallel(OMPBase):
        _OMPTYPE = "parallel"

        @staticmethod
        def apply(srccode, params, regiongoalname, args, combid, optid):
            log.debug("start {}".format(params))

            newsrccode = self.addPragma(srccode, params, regiongoalname,\
                    self.__OMPTYPE)

            return newsrccode

        @staticmethod
        def getOptName():
            return "OMPParallel"

