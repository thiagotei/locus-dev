'''

@author: thiago
'''

import re, sys
from icelib.util.globals import *


class AnnotParser:
    ''' THe parser used to extract annotations '''
    
    #get the XPP annotation until the end of the line

    __annot_begin = r'^( |\t)*!( |\t)*@ICE ([\w=]| |\t)*\n'
    __annot_mod_block = r'block=(\w)*'
    __annot_mod_endblock = r'endblock'
    __annot_mod_loop = r'data=(\w)*'

    __annot_begin_re = re.compile(__annot_begin, flags=re.MULTILINE)    
    __annot_block_re = re.compile(__annot_mod_block, flags=re.MULTILINE)
    __annot_endblock_re = re.compile(__annot_mod_endblock, flags=re.MULTILINE)
    __annot_loop_lbreak = re.compile(__annot_mod_loop, flags=re.MULTILINE)
    
    
    def __init__(self):
        '''To instatiate the annotation parser '''
        pass
    #---------------------------------------------
    
    # Check if there is any annotation on the current code
    def hasAnnot(code):
        return AnnotParser.getAnnotRE().search(code)
    hasAnnot = staticmethod(hasAnnot)
    
    def getAnnotRE():
        return AnnotParser.__annot_begin_re
    getAnnotRE = staticmethod(getAnnotRE)
    
#    def getAnnotModule(code):
#        debug("getAnnotModule code : %s " % code, name="AnnotParser")
#        module_id = XPP_NO_OPT
#        if(AnnotParser.__annot_vec_re.search(code)):
#            debug("Found OPT_VECT", name="AnnotParser")
#            module_id = XPP_OPT_VECT
#        elif(AnnotParser.__annot_vec_lbreak.search(code)):
#            debug("Found OPT_LBREAK", name="AnnotParser")
#            module_id = XPP_OPT_LBREAK
#        #else ... put all the modules here
#        return module_id
#    getAnnotModule = staticmethod(getAnnotModule)
    
    def getAnnotVecRE():
        return AnnotParser.__annot_vec_re
    getAnnotVecRE = staticmethod(getAnnotVecRE)
    #---------------------------------------------
    
    def parser(code, line_no = 1):        
        code_seq = []
        
        while True:
            
            match_obj = AnnotParser.__annot_begin_re.search(code)
            
            # If could not find the annotation stop parsing this file.
            if not match_obj:
                debug("[parser] Couldnt find anything else ")
                if code != '':
                    code_seq.append((code, line_no, False))
                break
            
            #get the leading non-annotation
            non_ann = code[:match_obj.start()]
            non_annot_line_no = line_no
            
            if non_ann != '':
                code_seq.append((non_ann, non_annot_line_no, False))
                
            
            index_newl = 0
            # index_newl = code[match_obj.end():].find('\n')
            # print "index %d " % index_newl
            ann = code[match_obj.start():match_obj.end()+index_newl]
            ann_line_no = line_no + code[:match_obj.start()].count('\n')
            
            code_seq.append((ann, ann_line_no, True))
            
            line_no += code[:match_obj.end()].count('\n')
            code = code[match_obj.end()+index_newl:]
        
        return code_seq
    parser = staticmethod(parser) 

    # get the attributes of the annotation found
    def parserAnnot(annotcode):        
        annotAttr = []
        match_block = AnnotParser.__annot_mod_block.search(annotcode)
        
        if match_block:
            debug("[parser][parserAnnot] matched block") 
       #     name = 
        else:
            match_loop = AnnotParser.__annot_mod_loop.search(annotcode)
             
            if match_loop:
                debug("[parser][parserAnnot] matched loop")
            else:
                debug("[parser][parserAnnot] matched nothing")


               
        return annotAttr
    parserAnnot = staticmethod(parserAnnot)

