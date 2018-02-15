'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.backend.srccode.writefiles import Writer
from icelib.frontend.srccode.annot.coderegionannot import CodeRegionAnnot
from icelib.ice import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX


log = logging.getLogger("Moya")

class Moya(AbstractOptTool):

    def __init__(self):
        pass

    @staticmethod
    def genPragma(filetype, moyatype, formclauses):
        """ filetype:c, c++, fortran """
        """ moyatype: specialize, declare"""
        """ clauses: given by user that omptypes can accept."""
        print type(formclauses)
        if filetype == ICE_CODEFILE_C or inputtype == ICE_CODEFILE_CXX:
            ret = "#pragma moya " + moyatype + " " + formclauses + "\n"
        elif filetype == ICE_CODEFILE_F:
            ret = "!$moya " + moyatype + " " + formclauses + "\n"
        else:
            log.warn("filetype not recognized.")
            ret = ""
        formclauses = ")"

        return ret


    class MoyaBase(object):

        def addPragma(self, srccode, params, regiongoalname, MOYATYPE):
            print type(self)
            newsrccode = copy.deepcopy(srccode)

            addpragmabefore = []
            for coreg in newsrccode:
                if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
                    # Add the pragmas before the code regions.
                    addpragmabefore.append(coreg)

            for coreg in addpragmabefore:
                pragma = Moya.genPragma(srccode.filetype, MOYATYPE, params)
                newcoreg = CodeRegionAnnot(pragma, False, None, 0, None )
                newsrccode.addBeforeCodeRegion(newcoreg, coreg)

            return newsrccode

    class Specialize(AbstractOptToolOpt, MoyaBase):
        __MOYATYPE = "specialize"

        @staticmethod
        def getParams():
            return {'ignore' : str, 'max': int}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        def apply(self, srccode, params, regiongoalname, args):
            log.debug("start {}".format(params))
            print "Specialize ",self.genClauses(params)
            newsrccode = self.addPragma(srccode, self.genClauses(params), regiongoalname,\
                    self.__MOYATYPE)

            Writer.writesrccode(newsrccode, args)

        @staticmethod
        def genClauses(params):
            formclauses = ""
            for k, c in params.iteritems():
                print "c ", c
                formclauses = formclauses + " " + k + "("+c+")"

            return formclauses

    class Declare(AbstractOptToolOpt, MoyaBase):
        __MOYATYPE = "declare"

        @staticmethod
        def getParams():
#            return {'clauses' : ['allocator', 'memsafe', 'noanalyze']}
            return {'clauses' : str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        def apply(self, srccode, params, regiongoalname, args):
            log.debug("start {}".format(params))

            print "declare ",self.genClauses(params)
            newsrccode = self.addPragma(srccode, self.genClauses(params), regiongoalname,\
                    self.__MOYATYPE)

            Writer.writesrccode(newsrccode, args)

        @staticmethod
        def genClauses(params):
            formclauses = ""
            for v in params.values():
                print "v ", v
                formclauses = formclauses + " " + v + " "

            return formclauses

