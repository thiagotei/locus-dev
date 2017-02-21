'''
@author: thiago
'''

import re
from icelib.util.globals import *

class TransfParser:
    """Parse the result generated from transformations. """

    __annot_transf = 'uiuc_\w+'
    __annot_transf_end = 'endlooptransformation'

    
    __annot_begin_c = r'^[ \t]*#pragma[ \t]+'+__annot_transf+'[ \t\w,.]*\n'
    __annot_end_c = r'^[ \t]*//[ \t]+'+__annot_transf_end+'[ \t]*\n'

    __annot_begin_f = r'^[ \t]*$![ \t]+'+__annot_transf+'[ \t\w,.]*\n'
    __annot_end_f = r'^[ \t]*![ \t]+'+__annot_transf_end+'[ \t]*\n'

    __annot_begin_c_re = re.compile(__annot_begin_c, flags=re.MULTILINE)
    __annot_end_c_re = re.compile(__annot_end_c, flags=re.MULTILINE)

    __annot_begin_f_re = re.compile(__annot_begin_f, flags=re.MULTILINE)
    __annot_end_f_re = re.compile(__annot_end_f, flags=re.MULTILINE)

    __annot_transf_re = re.compile(__annot_transf, flags=re.MULTILINE)
    __annot_transf_end_re = re.compile(__annot_transf_end, flags=re.MULTILINE)

    def __init__(self):
        debug("[TransfParser] Init")


    @staticmethod
    def parse(code, typefile, line_no=1):
        code_seq = []
        
        FOUND_BLOCK = 1  
        FOUND_ENDBLOCK = 2

        already_found_block = False
    
        while True:
            if typefile == ICE_CODEFILE_C:
                match_obj = TransfParser.__annot_begin_c_re.search(code)
                if not match_obj:
                   match_obj = TransfParser.__annot_end_c_re.search(code)                    
            elif typefile == ICE_CODEFILE_F:
                match_obj = TransfParser.__annot_begin_f_re.search(code)
                if not match_obj:
                   match_obj = TransfParser.__annot_end_f_re.search(code)
            
            # If could not find the annotation stop parsing this file.
            if not match_obj:
                debug("[TransfParser] Couldnt find anything else ")
                if code != '':
                    code_seq.append((code, line_no, False, None))
                break

    
            index_newl = 0
            # index_newl = code[match_obj.end():].find('\n')
            # print "index %d " % index_newl
            ann = code[match_obj.start():match_obj.end()+index_newl]
            ann_line_no = line_no + code[:match_obj.start()].count('\n')

            #parse the annotation  
            if(TransfParser.__annot_transf_re.search(ann)):
                debug("[TransfParser] Found uiuc open annotation!" )
                ann_found = FOUND_BLOCK
            elif(TransfParser.__annot_transf_end_re.search(ann)):
                debug("[TransfParser] Found uiuc close annotation!")
                ann_found = FOUND_ENDBLOCK

            else:
                sys.stderr.write("[TransfParser] ERROR! Did not found any annotation!\n")
                sys.stderr.flush()
                sys.exit(1)


            #get the leading non-annotation if that inside a opening block
            if ann_found == FOUND_BLOCK:
                non_ann = code[:match_obj.start()]
                non_annot_line_no = line_no
     
                if non_ann != '':
                    code_seq.append((non_ann, non_annot_line_no, False, None))

                already_found_block = True
                #code_ann = ann
                code_ann = ""
            elif ann_found == FOUND_ENDBLOCK:
                if not already_found_block:
                    err("Found an end block without finding the start of the block!", name="TransfParser")

                code_ann += code[:match_obj.start()]
                code_seq.append((code_ann, ann_line_no, True, None))


            line_no += code[:match_obj.end()].count('\n')
            code = code[match_obj.end()+index_newl:]

            last_ann_found = ann_found

        return code_seq

