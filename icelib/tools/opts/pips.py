'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy, shutil

from pyps import *

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean, Enum
from icelib.frontend.srccode.annot.readfiles import ReadSrcFile
from icelib.frontend.srccode.annot.coderegionannot import CodeRegionAnnot, Annot
from icelib.util.misc import readBuffer
from icelib.backend.srccode.writefiles import Writer
from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_F, ICE_CODEFILE_CXX

log = logging.getLogger("Pips")

class Pips(AbstractOptTool):

    _tmp_file_name = "pips-result"
    _tmp_file_extension_f = "f90"
    _tmp_file_extension_c = "c"
    _tmp_file_extension_cxx = "cpp"
    _initial_file_mark = "beginning of the file is here!"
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

            Pips.printCodeWithAnnot(newsrccode, args, tmpfilenameext)

            # removing previous output
            if os.path.isdir(tmpfilename+".database"):
                shutil.rmtree(tmpfilename+".database", True)

            #ws = workspace(tmpfilenameext, name=tmpfilename,deleteOnClose=True)
            ws = workspace(tmpfilenameext, name=tmpfilename,deleteOnClose=False)

            ws.props.ABORT_ON_USER_ERROR = True
            ws.props.LABEL_EXCEPTION = Pips._base_codereg_mark

            if 'matrix' not in params:
                log.error("Expecting param matrix!")
                sys.exit(1)

            #TODO We need to implement different labels for Pips if the same
            #code regions appears more than once in the same file

            if True:
                #TODO add include with functions from /home/thiago/Documents/pips/MYPIPS/prod/pips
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

            try:
                tranfsrccode = ReadSrcFile.parseSrcFile(\
                        tmpfilename+".database/Src/"+tmpfilenameext, srccode.filetype)

                # Removes the headers info that Pips adds after optimizes the file.
                #FIXME PipsParser.removePipsHeader(tranfsrccode)

                finaltransfcode = PipsParser.parse(tranfsrccode, regiongoalname)

            except Exception,e:
                #  return the original
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                print(exc_type, fname, exc_tb.tb_lineno)
                log.error("problem on parser: {}".format(e)) 
                raise 

            finally:
                log.error("Closing")

                # Close Pips workspace
                ws.close()

                # Remove temporary information generated by rose
                if not args.debug:
                    Pips.removeTmpFiles(tmpfilenameext)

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
    def printCodeWithAnnot(newsrccode, args, tmpfilename):
        Writer.writetmpsrccode(newsrccode, tmpfilename)

    @staticmethod
    def addLoopLabel(srccode, regiongoalname):
        newsrccode = copy.deepcopy(srccode)

        if srccode.filetype == ICE_CODEFILE_C or \
                srccode.typefile == ICE_CODEFILE_CXX:
            #annotbefore = Pips._annotpreamble + Pips._initial_loop_mark + ";\n" +\
            #            regiongoalname + ":\n"

            annotbefore = Pips._annotpreamble + Pips._initial_loop_mark + ""
            annotafter = Pips._annotpreamble + Pips._final_loop_mark + ""
            initialMark = "// " + Pips._initial_file_mark + "\n"
        elif srccode.filetype == ICE_CODEFILE_F:
            # FIXME it has not been tested with fortran so far
            annotbefore = regiongoalname + ""
            annotbefore = "! " + Pips._initial_loop_mark + "\n\n"+ regiongoalname + ":\n"
            annotafter = "! " + Pips._final_loop_mark + "\n"
            initialMark = "! "+ Pips._initial_file_mark + "\n"
        else:
            log.error("Typefile unrecognized.")
            sys.exit(1)

        # Also add mark in the beggining to the file so after Pips a  lot of
        # header information before the beginning when get the original file
        # without all the heards information.
        #FIXME add the mark after the includes because Pips replaces all the
        # includes.
        markCR = CodeRegionAnnot(initialMark, False, None, 0, None)
        newsrccode.addCodeRegion(markCR, 0)

        addlabelaround = []
        for coreg in newsrccode:
            if coreg.annotated and coreg.annotinfo.ident == regiongoalname:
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

    __annot_init_file_c = r'^[ \t]*//[ \t]+' + Pips._initial_file_mark + '[ \t]*\n'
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
    def removePipsHeader(srccode):
        """ Pips adds a lot of header info to their transformed files. This is
        to remove it. The mark I'm looking for here is assumed to happen only
        once. As soon as it is found all the info before it is discarded on the
        code region buffer."""

        for coreg in srccode:
            codebuf = coreg.buffer
            if srccode.filetype == ICE_CODEFILE_C or \
                srccode.filetype == ICE_CODEFILE_CXX:
                matchobj = PipsParser.__annot_initfile_c_re.search(codebuf)
            elif srccode.filetype == ICE_CODEFILE_F:
                matchobj = PipsParser.__annot_initfile_f_re.search(codebuf)

            if matchobj:
                coreg.buffer = codebuf[matchobj.end():]
                break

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
            log.debug("coreg:\n{}".format(codebuf))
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
                        replmntDict[coreg].append(CodeRegionAnnot(codeann, True, annlineno, 0, Annot(regiongoalname, Annot.LOOP, {})))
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
