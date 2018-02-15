'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean, Enum
from icelib.backend.srccode.writefiles import Writer
from icelib.frontend.srccode.annot.coderegionannot import CodeRegionAnnot
from icelib.util.misc import readBuffer
from icelib.ice import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX

log = logging.getLogger("OpenMP")

class OpenMP(AbstractOptTool):

    def __init__(self):
        pass

    @staticmethod
    def genPragma(filetype, omptype, clauses):
        """ filetype:c, c++, fortran """
        """ omptype: for, parallel """
        """ clauses: given by user that omptypes can accept."""

        formclauses = ""
        for c in clauses.values():
            formclauses = formclauses + " " + c

        if filetype == ICE_CODEFILE_C or inputtype == ICE_CODEFILE_CXX:
            ret = "#pragma omp " + omptype + " " + formclauses + "\n"
        elif filetype == ICE_CODEFILE_F:
            ret = "!$OMP " + omptype + " " + formclauses + "\n"
        else:
            log.warn("filetype not recognized.")
            ret = ""

        return ret

    class OMPBase(object):

        def addPragma(self, srccode, params, regiongoalname, OMPTYPE):
            print type(self)
            newsrccode = copy.deepcopy(srccode)

            addpragmabefore = []
            for coreg in newsrccode:
                if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
                    # Add the pragmas before the code regions.
                    addpragmabefore.append(coreg)

            for coreg in addpragmabefore:
                pragma = OpenMP.genPragma(srccode.filetype, OMPTYPE, params)
                newcoreg = CodeRegionAnnot(pragma, False, None, 0, None )
                newsrccode.addBeforeCodeRegion(newcoreg, coreg)

            return newsrccode

    class OMPFor(AbstractOptToolOpt, OMPBase):
        __OMPTYPE = "for"

        @staticmethod
        def getParams():
            return {'clauses' : str}

        @staticmethod
        def getSearchParams():
            return {'schedule': ['static', 'dynamic', 'guided', 'runtime',
                'auto'], 'chunk': int}

        @staticmethod
        def getSearchTypes():
            return {'schedule' : Enum, 'chunk' : Integer}

        def apply(self, srccode, params, regiongoalname, args):
            log.debug("start {}".format(params))

            newsrccode = self.addPragma(srccode, params, regiongoalname,\
                    self.__OMPTYPE)

            Writer.writesrccode(newsrccode, args)

    class OMPParallel(AbstractOptToolOpt):
        __OMPTYPE = "parallel"

        @staticmethod
        def getParams():
            return {'clauses' : str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @staticmethod
        def apply(srccode, params, regiongoal, args):
            log.debug("start {}".format(params))

            newsrccode = copy.deepcopy(srccode)

            for coreg in newsrccode:
                if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
                    # Read the replacement code.
                    coreg.buffer = readBuffer(params['source'])

            Writer.writesrccode(newsrccode, args)

