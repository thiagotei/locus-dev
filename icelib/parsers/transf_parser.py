'''
@author: thiago
'''

import re
from icelib.util.globals import *
from annot_parser import AnnotParser

class TransfParser:
    """Parse the result generated from transformations from Rose. """

    __annot_base_c = '^[ \t]*#pragma[ \t]+'
    __annot_base_cxx = '^[ \t]*#pragma[ \t]+'
    __annot_base_f = '^[ \t]*![ \t]*'
 
    __annot_transf = 'uiuc_\w+'
    __annot_transf_end = 'endlooptransformation'
    
    __annot_transf_begin_c = r''+__annot_transf+'[ \t\w,.]*\n'
    __annot_transf_end_c = r'^[ \t]*//[ \t]+'+__annot_transf_end+'[ \t]*\n'

    __annot_transf_begin_cxx = r''+__annot_transf+'[ \t\w,.]*\n'
    __annot_transf_end_cxx = r'^[ \t]*//[ \t]+'+__annot_transf_end+'[ \t]*\n'

    __annot_transf_begin_f = r'\$[ \t]+'+__annot_transf+'[ \t\w,.]*'
    __annot_transf_end_f = r''+__annot_transf_end+'[ \t]*'

   
    __annot_mod_block = 'block=\w+'
    __annot_mod_endblock = 'endblock'
    __annot_mod_loop = 'loop=\w+'
    __annot_mod_endloop = 'endloop'
    __annot_mod_keys = '\w+=[\w./*]+'
    __annot_begin_f = r''+__annot_base_f+'(('\
    +'@ICE[ \t]+('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+'|'\
    +__annot_mod_endloop+')[ \t]*([ \t]+'\
    +__annot_mod_keys+')*)|'\
    +__annot_transf_begin_f+'|'\
    +__annot_transf_end_f+')\n'

    __annot_begin_c = r'('+__annot_base_c+'('\
    +'@ICE[ \t]+('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+'|'\
    +__annot_mod_endloop+')('\
    +__annot_mod_keys+'| |\t)*\n|'\
    +__annot_transf_begin_c+')|'\
    +__annot_transf_end_c+')'

    __annot_begin_cxx = r'('+__annot_base_cxx+'('\
    +'@ICE[ \t]+('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+'|'\
    +__annot_mod_endloop+')('\
    +__annot_mod_keys+'| |\t)*\n|'\
    +__annot_transf_begin_cxx+')|'\
    +__annot_transf_end_cxx+')'

   

 #   __annot_transf_begin_c_re = re.compile(__annot_transf_begin_c, flags=re.MULTILINE)
 #   __annot_transf_end_c_re = re.compile(__annot_transf_end_c, flags=re.MULTILINE)

 #   __annot_transf_begin_f_re = re.compile(__annot_transf_begin_f, flags=re.MULTILINE)
 #   __annot_transf_end_f_re = re.compile(__annot_transf_end_f, flags=re.MULTILINE)

    __annot_transf_re = re.compile(__annot_transf, flags=re.MULTILINE)
    __annot_transf_end_re = re.compile(__annot_transf_end, flags=re.MULTILINE)

    __annot_begin_f_re = re.compile(__annot_begin_f, flags=re.MULTILINE)    
    __annot_begin_c_re = re.compile(__annot_begin_c, flags=re.MULTILINE)    
    __annot_begin_cxx_re = re.compile(__annot_begin_cxx, flags=re.MULTILINE)    
    __annot_block_re = re.compile(__annot_mod_block, flags=re.MULTILINE)
    __annot_endblock_re = re.compile(__annot_mod_endblock, flags=re.MULTILINE)
    __annot_loop_re = re.compile(__annot_mod_loop, flags=re.MULTILINE)
    __annot_endloop_re = re.compile(__annot_mod_endloop, flags=re.MULTILINE)
    __annot_keys_re = re.compile(__annot_mod_keys, flags=re.MULTILINE) 

    def __init__(self):
        debug("[TransfParser] Init")


    @staticmethod
    def parse(code, typefile, line_no=1):
        code_seq = []
        
        FOUND_NOTHING = 0
        FOUND_TRANSF_BLOCK = 1  
        FOUND_TRANSF_ENDBLOCK = 2
        FOUND_BLOCK = 3
        FOUND_ENDBLOCK = 4
        FOUND_LOOP = 5
        FOUND_ENDLOOP = 6
        
        last_ann_found =  FOUND_NOTHING
    
        while True:
            if typefile == ICE_CODEFILE_C:
                match_obj = TransfParser.__annot_begin_c_re.search(code)
            elif typefile == ICE_CODEFILE_CXX:
                match_obj = TransfParser.__annot_begin_cxx_re.search(code)
            elif typefile == ICE_CODEFILE_F:
                match_obj = TransfParser.__annot_begin_f_re.search(code)
            
            # If could not find the annotation stop parsing this file.
            if not match_obj:
                debug("Couldnt find anything else!", name="TransfParser", level=5)
                if code != '':
                    code_seq.append((code, line_no, False, None))
                break

    
            index_newl = 0
            # index_newl = code[match_obj.end():].find('\n')
            # print "index %d " % index_newl
            ann = code[match_obj.start():match_obj.end()+index_newl]
            ann_line_no = line_no + code[:match_obj.start()].count('\n')
            debug("Ann found {} line num {}".format(ann, ann_line_no), name="TransfParser", level=4)  

            #parse the annotation  
            if(TransfParser.__annot_transf_re.search(ann)):
                debug("Found uiuc transf open annotation!", name="TransfParser", level=5)
                ann_found = FOUND_TRANSF_BLOCK

            elif(TransfParser.__annot_transf_end_re.search(ann)):
                debug("Found uiuc transf close annotation!", name="TransfParser", level=5)
                ann_found = FOUND_TRANSF_ENDBLOCK
                if last_ann_found != FOUND_TRANSF_BLOCK:
                    err("Found an endtransf without an transf annotation!", name="TransfParser")

            elif(TransfParser.__annot_block_re.search(ann)):
                debug("Found uiuc block open annotation!", name="TransfParser", level=5)
                ann_found = FOUND_BLOCK
                annot_keys = AnnotParser.parserAnnot(ann)
                debug("Keys %s" % annot_keys) 

            elif(TransfParser.__annot_endblock_re.search(ann)):
                debug("Found uiuc block close annotation!", name="TransfParser", level=5)
                ann_found = FOUND_ENDBLOCK
                if last_ann_found != FOUND_BLOCK:
                    err("Found an endblock without an block annotation!", name="TransfParser")

            elif(TransfParser.__annot_loop_re.search(ann)):
                debug("Found uiuc loop open annotation!", name="TransfParser", level=5)
                ann_found = FOUND_LOOP
                annot_keys = AnnotParser.parserAnnot(ann)
                debug("Keys %s" % annot_keys) 

            elif(TransfParser.__annot_endloop_re.search(ann)):
                debug("Found uiuc loop close annotation!", name="TransfParser", level=5)
                ann_found = FOUND_ENDLOOP
                if last_ann_found != FOUND_LOOP:
                    err("Found an endloop without an loop annotation!", name="TransfParser")

            else:
                err("Did not find any annotation!", name="TransfParser")

            #get the leading non-annotation if that inside a opening block
            if ann_found == FOUND_TRANSF_BLOCK or \
                ann_found == FOUND_BLOCK or \
                ann_found == FOUND_LOOP:
                non_ann = code[:match_obj.start()]
                non_annot_line_no = line_no
     
                if non_ann != '':
                    code_seq.append((non_ann, non_annot_line_no, False, None))

                #code_ann = ann
                code_ann = ""

            elif ann_found == FOUND_ENDBLOCK or \
                ann_found == FOUND_ENDLOOP:
                code_ann += code[:match_obj.start()]
                code_seq.append((code_ann, ann_line_no, True, annot_keys))

            elif ann_found == FOUND_TRANSF_ENDBLOCK:
                code_ann += code[:match_obj.start()]
                code_seq.append((code_ann, ann_line_no, True, None))


            line_no += code[:match_obj.end()].count('\n')
            code = code[match_obj.end()+index_newl:]

            last_ann_found = ann_found

        return code_seq

