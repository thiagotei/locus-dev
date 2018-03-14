'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy, shutil

from pyps import *

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean, Enum
from icelib.frontend.srccode.regex.sourcecode import SourceCode
from icelib.frontend.srccode.regex.coderegionannot import CodeRegionAnnot, Annot
from icelib.util.misc import readBuffer
from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX

log = logging.getLogger("Pips")

class Pips(AbstractOptTool):

    _tmp_file_name = "pips-result"
    _tmp_file_extension_f = "f90"
    _tmp_file_extension_c = "c"
    _tmp_file_extension_cxx = "cpp"
    _initial_file_mark = "PIPS include guard end:"
    _base_codereg_mark = "coregopt"
    _initial_loop_mark = _base_codereg_mark+"begin"
    _final_loop_mark = _base_codereg_mark+"end"
    _annotpreamble = ""

    def __init__(self):
        pass

    class Tiling(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'matrix' : str}

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "Pips"

        @staticmethod
        def getOptName():
            return "Tiling"

        #TODO Make this reusable by other optimzations Remove it from this class
        def apply(self, srccode, params, regiongoalname, args, combid, optid):
            log.debug("start {}".format(params))

            try:
                newsrccode, nlabels = Pips.addLoopLabel(srccode, regiongoalname)

                tmpfilename = Pips._tmp_file_name+'-'+\
                    args.suffixinfo+'-comb-'+\
                    str(combid)+'-'+str(optid)+'-'+self.getOptName()

                if srccode.filetype == ICE_CODEFILE_C:
                    tmpfilenameext = tmpfilename +'.'+ Pips._tmp_file_extension_c
                elif srccode.filetype == ICE_CODEFILE_CXX:
                    tmpfilenameext = tmpfilename +'.'+ Pips._tmp_file_extension_cxx
                elif srccode.filetype == ICE_CODEFILE_F:
                    tmpfilenameext = tmpfilename +'.'+ Pips._tmp_file_extension_f

                newsrccode.writetofile(tmpfilenameext)

                # removing previous output
                if os.path.isdir(tmpfilename+".database"):
                    shutil.rmtree(tmpfilename+".database", True)

            except Exception, e:
                #  return the original
                log.error("problem on preparing input for Pips: {}".format(e)) 
                raise

            try:
                ws = workspace(tmpfilenameext, name=tmpfilename,deleteOnClose=not args.debug)

                if not ws:
                    raise RuntimeError("Could not create Pips workspace.")

            except Exception, e:
                log.error("problem Pips workspace: {}".format(e)) 
                raise

            try:
                ws.props.ABORT_ON_USER_ERROR = True
                ws.props.LABEL_EXCEPTION = Pips._base_codereg_mark

                if 'matrix' not in params:
                    log.error("Expecting param matrix!")
                    sys.exit(1)

                #Different labels for Pips if the same
                #code regions appears more than once in the same file
                for cur in xrange(nlabels):
                    curlabel = Pips._initial_loop_mark+str(cur)
                    for fct in ws.all_functions:
                        log.debug("Function {}".format(fct))
                        loop = Pips.findLoopWithLabel(fct.loops(),\
                                curlabel)
                        if loop:
                            loop.loop_tiling(matrix=params['matrix'])
                        else:
                            log.warn("Function {} no loop with "
                                    "label {}.".format(fct.name, curlabel))
                        #fct.display()

                # Remove all the labels in the code that are not on LABEL_EXCEPTION
                # pattern
                for fct in ws.all_functions:
                    fct.clean_labels()

                # Reunite the optmized file and all functions as a single file.
                ws.all.unsplit() 

                tranfsrccode = SourceCode(
                        tmpfilename+".database/Src/"+tmpfilenameext,
                        srccode.filetype).readandparse()

                # Removes the headers info that Pips adds after optimizes the file.
                if srccode.filetype == ICE_CODEFILE_C or \
                        srccode.filetype == ICE_CODEFILE_CXX:
                    nopipsheader = PipsParser.fixPipsHeader(tranfsrccode)

                else:
                    nopipsheader = tranfsrccode

                finaltransfcode = PipsParser.parse(nopipsheader, regiongoalname)

            except Exception,e:
                #  return the original
                log.exception("problem on optimizing with Pips: {}".format(e)) 
                raise

            finally:
                log.debug("Closing")

                # Close Pips workspace
                ws.close()

                # Remove temporary information generated by rose
                if not args.debug:
                    Pips.removeTmpFiles(tmpfilenameext)
            #end try

            # Put back the info in the structure of the optimized code.
            # This is done to the next loop optimizations.
            # On the same loop, see the same keys.
            finaltransfcode.makeMetadataCoherent(srccode)

            return finaltransfcode

    @staticmethod
    def findLoopWithLabel(loops, label):
        """This function is to be used with loops type from the tools Pips.
        It recursively look for a label on the loop nests. It assumes each label
        is unique in each function."""

        for l1 in loops:
#            log.debug("Loop {}".format(l1.label))
            if l1.label == label:
#                log.debug("Found!!! {}".format(l1.label))
                return l1
            else:
#                log.debug("Down one level. ".format())
                ret = Pips.findLoopWithLabel(l1.loops(), label)
#                log.debug("Up one level. Ret {}".format(None if ret == None else ret.label))
                if ret:
                    return ret
        return None

    @staticmethod
    def addLoopLabel(srccode, regiongoalname):
        newsrccode = copy.deepcopy(srccode)

        if srccode.filetype == ICE_CODEFILE_C or \
                srccode.typefile == ICE_CODEFILE_CXX:
            #annotbefore = Pips._annotpreamble + Pips._initial_loop_mark + ";\n" +\
            #            regiongoalname + ":\n"

            annotbefore = Pips._annotpreamble + Pips._initial_loop_mark + ""
            annotafter = Pips._annotpreamble + Pips._final_loop_mark + ""
            #initialMark = "// " + Pips._initial_file_mark + "\n"
        elif srccode.filetype == ICE_CODEFILE_F:
            # FIXME it has not been tested with fortran so far
            annotbefore = regiongoalname + ""
            annotbefore = "! " + Pips._initial_loop_mark + "\n\n"+ regiongoalname + ":\n"
            annotafter = "! " + Pips._final_loop_mark + "\n"
            #initialMark = "! "+ Pips._initial_file_mark + "\n"
        else:
            log.error("Typefile unrecognized.")
            sys.exit(1)

        # Also add mark in the beggining to the file so after Pips a  lot of
        # header information before the beginning when get the original file
        # without all the heards information.
        # add the mark after the includes because Pips replaces all the
        # includes.
        # Latest: This is unecessary I'm using the own mark from pips.
#        markCR = CodeRegionAnnot(initialMark, False, None, 0, None)
#        newsrccode.addCodeRegion(markCR, 0)

        addlabelaround = []
        for coreg in newsrccode.annotated():
            if coreg.label == regiongoalname:
                addlabelaround.append(coreg)

        crindex = 0
        for coreg in addlabelaround:
            log.debug("{}\n{}".format(crindex, coreg.buffer))

            annotbeforetmp = annotbefore + str(crindex) + ":\n"
            before = CodeRegionAnnot(annotbeforetmp, False, None, 0, None)
            log.debug("repr before\n{}".format(before))
            newsrccode.addBeforeCodeRegion(before, coreg)

            annotaftertmp = annotafter+str(crindex)+":;\n"
            after = CodeRegionAnnot(annotaftertmp, False, None, 0, None)
            log.debug("repr after\n{}".format(after))
            newsrccode.addAfterCodeRegion(after, coreg)
            coreg.printannot = False

            crindex += 1
    
#        print  "**==##----\n", newsrccode 
        return newsrccode, crindex

    @staticmethod
    def removeTmpFiles(tmpfilename):
        try:
            # remove the tmp file input for rose
            os.remove(tmpfilename)

        except Exception, e:
            log.error("Error removing tmp files. {}".format(e))

class PipsParser(object):
    """  Parse the result generated from transformations from Pips. """
    import re

    __annot_init_file_c = r'^[ \t]*//[ \t]+' + Pips._initial_file_mark + \
    '[ \t]*(#\w+[ \t]*<\w+\.\w+>)[ \t]*\n'
    __annot_init_file_f = r'^\$[ \t]+' + Pips._initial_file_mark + '[ \t]*\n'

#    __annot_base_c = '^[ \t]*#pragma[ \t]+'
#    __annot_base_cxx = __annot_base_c 
#    __annot_base_f = '^[ \t]*![ \t]*'

    # loop_marks + id number + :
    __annot_transf = Pips._initial_loop_mark + '[\d]*:'
    __annot_transf_end = Pips._final_loop_mark + '[\d]*:[ \t]*;'

    __annot_transf_begin_c = r'^[ \t]*'+__annot_transf+'[ \t]*\n'
    __annot_transf_end_c = r'^[ \t]*'+__annot_transf_end+'[ \t]*\n'

    # Not tested with Fortran
    __annot_transf_begin_f = r'^\$[ \t]+'+__annot_transf+'[ \t]*'
    __annot_transf_end_f = r'^\$[ \t]+'+__annot_transf_end+'[ \t]*'

    __annot_begin_f = r'('\
    +__annot_transf_begin_f+'|'\
    +__annot_transf_end_f+')\n'

#    __annot_begin_c = r'('+__annot_base_c+'('\
#    +__annot_transf_begin_c+')|'\
#    +__annot_transf_end_c+')'

    __annot_begin_c = r'('\
    +__annot_transf_begin_c+'|'\
    +__annot_transf_end_c+')'

    __annot_transf_re = re.compile(__annot_transf, flags=re.MULTILINE)
    __annot_transf_end_re = re.compile(__annot_transf_end, flags=re.MULTILINE)

    __annot_begin_f_re = re.compile(__annot_begin_f, flags=re.MULTILINE)
    __annot_begin_c_re = re.compile(__annot_begin_c, flags=re.MULTILINE)

    __annot_initfile_f_re = re.compile(__annot_init_file_f, flags=re.MULTILINE)
    __annot_initfile_c_re = re.compile(__annot_init_file_c, flags=re.MULTILINE)

    def __init__(self):
        pass

    @staticmethod
    def fixPipsHeader(srccode):
        """ Pips adds a lot of header info to their transformed files. This is
        to remove it. The mark I'm looking for here is assumed to happen only
        once. As soon as it is found all the info before it is discarded on the
        code region buffer."""

        lineno = 1
        newsrccode = copy.deepcopy(srccode)
        replmntDict = {}

        # these headear are supposed to be in 1st coreg always.
        coreg = newsrccode[0]

        codebuf = coreg.buffer
        #loop through the coreg, it may have multiples includes to find 
        while True:
            if srccode.filetype == ICE_CODEFILE_C or \
                    srccode.filetype == ICE_CODEFILE_CXX:
                matchobj = PipsParser.__annot_initfile_c_re.search(codebuf)

            elif srccode.filetype == ICE_CODEFILE_F:
                matchobj = PipsParser.__annot_initfile_f_re.search(codebuf)

            if not matchobj:
                log.debug("Couldnt find anything!")
                if codebuf != '' and coreg in replmntDict:
                    replmntDict[coreg].append(CodeRegionAnnot(codebuf, False, lineno, 0, None))
                break

            # Found the mark for includes
            if coreg not in replmntDict:
                replmntDict[coreg] = []

            strinclude = matchobj.group(1)+'\n'
            replmntDict[coreg].append(CodeRegionAnnot(strinclude, False, lineno, 0, None))

            log.debug("found pips header and replacing by: {}".format(strinclude))

            lineno += 1 
            codebuf = codebuf[matchobj.end():]

        #end while true

        # Add new parsed code regions to the newsrccode
        for origcoreg, newcoregs in replmntDict.iteritems():
            # newcoderegs are in a list
            for newcrg in newcoregs:
                newsrccode.addBeforeCodeRegion(newcrg, origcoreg)
            # endfor
            newsrccode.deleteCodeRegion(origcoreg)
        # endfor

        # add include of pips functions
        newcrg = CodeRegionAnnot(_pips_function_h, False, lineno, 0, None)
        firstcoreg = newsrccode[0]
        newsrccode.addBeforeCodeRegion(newcrg, firstcoreg)

        return newsrccode

    @staticmethod
    def parse(srccode, regiongoalname):
        """ This assumes parsing back the results of a one or more
        nonoverlapping code regions with the same id. This means that the
        srccode is already in the ICE srccode data structure."""

        newsrccode = copy.deepcopy(srccode)

        lineno = 1
        FOUND_NOTHING = 0
        FOUND_TRANSF_BLOCK = 1
        FOUND_TRANSF_ENDBLOCK = 2
        lastannfound = FOUND_NOTHING

        replmntDict = {}

        for coreg in newsrccode:
            codebuf = copy.deepcopy(coreg.buffer) # copying the buf for safety reasons
            log.debug("coreg:\n{}".format(codebuf[-200:]))
            while True:
                if newsrccode.filetype == ICE_CODEFILE_C or \
                    newsrccode.filetype == ICE_CODEFILE_CXX:
                    matchobj = PipsParser.__annot_begin_c_re.search(codebuf)
                elif newsrccode.filetype == ICE_CODEFILE_F:
                    matchobj = PipsParser.__annot_begin_f_re.search(codebuf)

                if not matchobj:
                    log.debug("Couldnt find anything!")
                    if codebuf != '' and coreg in replmntDict:
                        replmntDict[coreg].append(CodeRegionAnnot(codebuf, False, lineno, 0, None))
                    break

                indexnewl = 0
                # index_newl = code[match_obj.end():].find('\n')
                # print "index %d " % index_newl
                ann = codebuf[matchobj.start():matchobj.end()+indexnewl]
                annlineno = lineno + codebuf[:matchobj.start()].count('\n')
                log.debug("Ann found {} line num {}".format(ann, annlineno))

                #parse the annotation  
                if(PipsParser.__annot_transf_re.search(ann)):
                    log.debug("Found label open annotation!")
                    annfound = FOUND_TRANSF_BLOCK

                elif(PipsParser.__annot_transf_end_re.search(ann)):
                    log.debug("Found label close annotation!")
                    annfound = FOUND_TRANSF_ENDBLOCK
                    if lastannfound != FOUND_TRANSF_BLOCK:
                        log.error("Found an endtransf without an transf annotation!")

                #get the leading non-annotation if that inside a opening block
                if annfound == FOUND_TRANSF_BLOCK:
                    non_ann = codebuf[:matchobj.start()]
                    non_annot_line_no = lineno
                    if coreg not in replmntDict:
                        replmntDict[coreg] = []

                    if non_ann != '':
                        #code_seq.append((non_ann, non_annot_line_no, False, None))
                        try:
                            replmntDict[coreg].append(CodeRegionAnnot(non_ann, False, non_annot_line_no, 0, None))
                        except KeyError, ke:
                            log.error("replmntDict do not contain:\n{}.".format(coreg))
                            raise
                        except Exception, e:
                            _, _, exc_tb = sys.exc_info()
                            log.error("{} - line {}".format(e,exc_tb.tb_lineno))
                            raise
                        else:
                            log.debug("found_transf_block non_ann: {}".format( non_ann))


                    #codeann = ann
                    codeann = ""

                elif annfound == FOUND_TRANSF_ENDBLOCK:
                    codeann += codebuf[:matchobj.start()]
                    try:
                        replmntDict[coreg].append(CodeRegionAnnot(codeann, True,
                            annlineno, 0, Annot(regiongoalname, CodeRegionAnnot.LOOP, {})))
                    except KeyError, ke:
                        log.error("replmntDict do not contain:\n{}.".format(coreg))
                        raise
                    except Exception, e:
                        _, _, exc_tb = sys.exc_info()
                        log.error("{} - line {}".format(e,exc_tb.tb_lineno))
                        raise
                    else:
                        log.debug("found_transf_endblock codeann: {}".format( codeann))

                lineno += codebuf[:matchobj.end()].count('\n')
                codebuf = codebuf[matchobj.end()+indexnewl:]

                lastannfound = annfound
            #end while true
        #end for codereg

        # Add new parsed code regions to the newsrccode
        for origcoreg, newcoregs in replmntDict.iteritems():
            # newcoderegs are in a list
            for newcrg in newcoregs:
                newsrccode.addBeforeCodeRegion(newcrg, origcoreg)
            # endfor
            newsrccode.deleteCodeRegion(origcoreg)
        # endfor

        return newsrccode

_pips_function_h = r"""#ifndef PIPS_HEADER_
#define PIPS_HEADER_
/* PIPS run-time support for C code generation
 *
 * Low-level functions used by the PIPS code generation algorithms:
 * * pips_min(int x1, in x2, int x3...)
 * * pips_max(int x1, int x2, in x3...)
 * * idiv(x,y)
 * * ...
 *
 * Some of these overloaded functions are available as intrinsics MIN
 * and MAX.
 *
 * For pips_min() and pips_max(), the first argument is the number of
 * effective arguments, the second argument is the first effective
 * argument and other arguments are passed as varargs. For instance:
 *
 * pips_min(5, 1, 2, 3, 4, 5);
 *
 * Initially, the source code for these two operators has been available in
 * validation/Hyperplane/run_time.src/pips_run_time.c
 */

//#define PIPS_C_MIN_OPERATOR_NAME        "pips_min"
//#define PIPS_C_MAX_OPERATOR_NAME        "pips_max"

// Old implementation inefficient for execution time, but can have "infinite" number of arguments
// #include <stdarg.h>
//
// int pips_min(int count, int first,  ...)
// {
//     va_list ap;
//     int j;
//     int min = first;
//     va_start(ap, first);
//     for(j=0; j<count-1; j++) {
//         int next =va_arg(ap, int);
//         min = min<next? min : next;
//     }
//     va_end(ap);
//     return min;
// }
//
// int pips_max(int count, int first,  ...)
// {
//     va_list ap;
//     int j;
//     int max = first;
//     va_start(ap, first);
//     for(j=0; j<count; j++) {
//         int next =va_arg(ap, int);
//         max = max>next? max : next;
//     }
//     va_end(ap);
//     return max;
// }


/* Alternative implementation provided by Fabien Coelho for up to 6 arguments.
 * Some improve by NL to try to make them more generic.
 * There is a ternaire test version (commented) and a if/then/else test version.
 * inline to be considered need to be compiled with minimum of -O1 or -Ofast
 *   -O0 or without -O no inlining is done
 * It is supposed to be as efficient as Fortran MIN and MAX intrinsics
 */

// type of pips_min/pips_max functions
#define mytype float

#define pips_min(n, ...)                    \
  pips_min_ ## n(__VA_ARGS__)
#define pips_max(n, ...)                    \
  pips_max_ ## n(__VA_ARGS__)

// To generate a list of argument with mytype, up to 6 args
#define argument_var1(mytype, a, ...) mytype a
#define argument_var2(mytype, a, ...) mytype a, argument_var1(mytype, __VA_ARGS__)
#define argument_var3(mytype, a, ...) mytype a, argument_var2(mytype, __VA_ARGS__)
#define argument_var4(mytype, a, ...) mytype a, argument_var3(mytype, __VA_ARGS__)
#define argument_var5(mytype, a, ...) mytype a, argument_var4(mytype, __VA_ARGS__)
#define argument_var6(mytype, a, ...) mytype a, argument_var5(mytype, __VA_ARGS__)

//definition of the body of pips_min and pips_max function
// ternaire version
// #define pips_min_return(mytype, m, a1, a2, ...) \
//   return a1 < a2 ? pips_min(m, a1, __VA_ARGS__) :  pips_min(m, a2, __VA_ARGS__);
// if/then/else version
#define pips_min_return(mytype, m, a1, a2, ...) \
  {                                     \
    mytype r;                           \
    if (a1<a2)                          \
      r=pips_min(m, a1, __VA_ARGS__);   \
    else                                \
      r=pips_min(m, a2, __VA_ARGS__);   \
    return r;                           \
  }
// #define pips_max_return(mytype, m, a1, a2, ...) \
//   return a1 > a2 ? pips_max(m, a1, __VA_ARGS__) :  pips_max(m, a2, __VA_ARGS__);
#define pips_max_return(mytype, m, a1, a2, ...) \
  {                                     \
    mytype r;                           \
    if (a1>a2)                          \
      r=pips_max(m, a1, __VA_ARGS__);   \
    else                                \
      r=pips_max(m, a2, __VA_ARGS__);   \
    return r;                           \
  }

//declaration of pips_min_n function, n is the number of variables to compare
// m must be n-1 value
#define pips_min_decl(mytype, n, m, ...) \
  __inline__ mytype pips_min_ ## n(argument_var ## n(mytype, __VA_ARGS__)) { \
    pips_min_return(mytype, m, __VA_ARGS__) \
  }
#define pips_max_decl(mytype, n, m, ...) \
  __inline__ mytype pips_max_ ## n(argument_var ## n(mytype, __VA_ARGS__)) { \
    pips_max_return(mytype, m, __VA_ARGS__) \
  }

// X macro to declare pips_min_n/pips_max_n functions
#define X_pips_decl(mytype, _) \
  _(mytype, 3, 2, i1, i2, i3) \
  _(mytype, 4, 3, i1, i2, i3, i4) \
  _(mytype, 5, 4, i1, i2, i3, i4, i5) \
  _(mytype, 6, 5, i1, i2, i3, i4, i5, i6)

//The basic pips_min_2/pips_max_2 must be manually declared
// __inline__ mytype pips_min_2(mytype i1, mytype i2)
// {
//   return i1 < i2? i1: i2;
// }
__inline__ mytype pips_min_2(mytype i1, mytype i2)
{
  mytype r;
  if (i1<i2)
    r=i1;
  else
    r=i2;
  return r;
}
// __inline__ mytype pips_max_2(mytype i1, mytype i2)
// {
//   return i1 > i2? i1: i2;
// }
__inline__ mytype pips_max_2(mytype i1, mytype i2)
{
  mytype r;
  if (i1>i2)
    r=i1;
  else
    r=i2;
  return r;
}

// declaration of pips_min_n functions
X_pips_decl(mytype, pips_min_decl)
// declaration of pips_max_n functions
X_pips_decl(mytype, pips_max_decl)
#define  EDIV(x,y) ((x<0)?((x-y+1)/y):((x)/y))
#endif
"""
