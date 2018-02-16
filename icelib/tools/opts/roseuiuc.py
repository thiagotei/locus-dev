'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean

log = logging.getLogger("RoseUiuc")

class RoseUiuc(AbstractOptTool):
    """ The class has nested classes that represent the optimizations.
        The Params of the optimizaton class represents info to the optimization
        that are fixed. The SearchParams represents infos that can be searched
        through.
        They have a method with a dict that inform types for each case.
        The SearchParams type must be a list a must have  a field 'type' with
        the possible types of the search parameters. 
        The Param type must be unique (no in a list).
    """

    __file_dir = "." 
    __tmp_file_name = "tmp"
    __tmp_file_extension_f = "f90"
    __tmp_file_extension_c = "c"
    __tmp_file_extension_cxx = "cpp"
    __tool_dir = "../tools/rose"

    def __init__(self):
#        AbstractOptTool.__init__(self, "RoseUiuc")
        log.debug("RoseUiuc init")

    class Interchange(AbstractOptToolOpt):

        def __init__(self):
            log.debug("Interchange")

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

        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass

    class Stripmine(AbstractOptToolOpt):

        def __init__(self):
            log.debug("Stripmine")

        @staticmethod
        def getParams():
            """There are mandatory parameters of the optimizations\
            They do not have anything to search or optimize. 
            The type is the type of the search."""
            return {'loop': int, 'type': str}

        @staticmethod
        def getSearchParams():
            """There are parameters related to the search.\
            It depends on the search tool which one are mandatory.
            This is the type required by the tool."""
            return {'factor': int}

        @staticmethod
        def getSearchTypes():
            """This is the type used to decribe the optimization space."""
            """1st one is the defaut."""
            return {'factor': [Integer, PowerOfTwo]}

        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass


    class UnrollAndJam(AbstractOptToolOpt):

        def __init__(self):
            log.debug("UnrollAndJam")

        @staticmethod
        def getParams():
            return {'loop': int, 'type': str }

        @staticmethod
        def getSearchParams():
            return {'factor': int}

        @staticmethod
        def getSearchTypes():
            return {'factor': [Integer, PowerOfTwo]}
        
        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass

    class Unroll(AbstractOptToolOpt):
        __PRAGMA = "uiuc_unroll"

        def __init__(self):
            log.debug("Unroll")

        @staticmethod
        def getParams():
            return {'loop': int, 'type': str }

        @staticmethod
        def getSearchParams():
            return {'factor': int}

        @staticmethod
        def getSearchTypes():
            return {'factor': [Integer, PowerOfTwo]}
        
        @staticmethod
        def apply(srccode, params, regiongoalname, args):
            log.debug("start")

            try:
                praginfo = self.__PRAGMA + " " + params.get('loop') + " " +\
                params.get("factor")
            except KeyError, e:
                log.error("Could not find the info required. {}".format(e))

            newsrccode = RoseUiuc.transform(srccode)
            return newsrccode

    @staticmethod
    def transform(srccode, praginfo, regiongoalname, combind, optid, optname, args):

        # Add the loop annot required by the RoseUiuc tool
        newsrccode = RoseUiuc.addRoseUiucLoopAnnot(srccode, regiongoalname,\
                praginfo)

        tmpfilename = RoseUiuc.__tmp_file_name+'-'+\
                    args.suffixinfo+'-comb-'+\
                    str(combind)+'-'+str(optid)+'-'+optname

        if srccode.typefile == ICE_CODEFILE_C:
            tmpfilename = tmpfilename + RoseUiuc.__tmp_file_extension_c
        elif srccode.typefile == ICE_CODEFILE_CXX:
            tmpfilename = tmpfilename + RoseUiuc.__tmp_file_extension_cxx
        elif srccode.typefile == ICE_CODEFILE_F:
            tmpfilename = tmpfilename + RoseUiuc.__tmp_file_extension_f

        RoseUiuc.printCodeWithAnnot(newsrccode)

        # Write the code with the required info added

        # Look for .dep file 
        # If it exists use it appended to rose command

        # Call Rose command

        # Read it back the resulting optimized file

        # Remove temporary information generated by rose

        # Put back the info in the structure of the optimized code.
        # This is done to the next loop optimizations.
        # On the same loop, see the same keys.

        
        return newsrccode

    @staticmethod
    def printCodeWithAnnot(newsrccode, tmpfilename):
        Writer.writesrccode(newsrccode, args)

    @staticmethod
    def toolPath(name):
        reltoolspath =
        os.path.dirname(__file__)+"/"+RoseUiuc.__tool_dir+"/"+name+"/"+name
        abstoolpath = os.path.abspath(reltoolspath)
        return abstoolpath

    @staticmethod
    def addRoseUiucLoopAnnot(srccode, regiongoalname, val):
        newsrccode = copy.deepcopy(newsrccode)

        addpragmaaround = []
        for coreg in newsrccode:
            if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
                addpragmaaround.append(coreg)

        if srccode.typefile == ICE_CODEFILE_C or \
                srccode.typefile == ICE_CODEFILE_CXX:
            annotbefore = "#pragma " + val
            annotafter = "// endlooptransformation"
        else srccode.typefile == ICE_CODEFILE_F:
            annotbefore = "!$ " + val
            annotafter = "! endlooptransformation"

        for coreg in addpragmaaround:
            before = CodeRegionAnnot(annotbefore, False, None, 0, None)
            newsrccode.addBeforeCodeRegion(before, coreg)

            after = CodeRegionAnnot(annotafter, False, None, 0, None)
            newsrccode.addAfterCodeRegion(after, coreg)
            coreg.printannot = False

        return newsrccode
