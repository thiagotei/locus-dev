'''

@author: thiago
'''

import re, sys
from icelib.util.globals import *


class ImpAnnotParser:
    ''' THe parser used to replace imperative annotations '''
    
    #get the XPP annotation until the end of the line

    __annot_mod_rt = 'runtime=\w+'
    __annot_main_f = r'^[ \t]*![ \t]*@ICE[ \t]*('\
    +__annot_mod_rt+')[ \t]*\n'
    __annot_main_c = r'^[ \t]*#pragma[ \t]+@ICE[ \t]*('\
    +__annot_mod_rt+')[ \t]*\n'
    __annot_main_cxx = r'^[ \t]*#pragma[ \t]+@ICE[ \t]*('\
    +__annot_mod_rt+')[ \t]*\n'
    __annot_mod_rt_b = 'runtime=begin'
    __annot_mod_rt_e = 'runtime=end'

    __annot_main_f_re = re.compile(__annot_main_f, flags=re.MULTILINE)    
    __annot_main_c_re = re.compile(__annot_main_c, flags=re.MULTILINE)    
    __annot_main_cxx_re = re.compile(__annot_main_cxx, flags=re.MULTILINE)    
    __annot_rt_re   = re.compile(__annot_mod_rt, flags=re.MULTILINE)    
    __annot_rt_b_re = re.compile(__annot_mod_rt_b, flags=re.MULTILINE) 
    __annot_rt_e_re = re.compile(__annot_mod_rt_e, flags=re.MULTILINE) 
    
    def __init__(self):
        '''To instatiate the imperative annotation parser '''
        pass
    #---------------------------------------------
    
    # Check if there is any annotation on the current code
    def hasImpAnnot(code):
        return ImpAnnotParser.getAnnotRE().search(code)
    hasImpAnnot = staticmethod(hasImpAnnot)
    
    def getImpAnnotRE():
        return ImpAnnotParser.__annot_rt_re
    getImpAnnotRE = staticmethod(getImpAnnotRE)
    
    #---------------------------------------------
    
    def parser(code, typefile):        
        code_seq = ""
        has_ann = False

        while True:
            if typefile == ICE_CODEFILE_C: 
                match_obj = ImpAnnotParser.__annot_main_c_re.search(code)
            elif typefile == ICE_CODEFILE_CXX: 
                match_obj = ImpAnnotParser.__annot_main_cxx_re.search(code)
            elif typefile == ICE_CODEFILE_F:
                match_obj = ImpAnnotParser.__annot_main_f_re.search(code)
            
            # If could not find the annotation stop parsing this file.
            if not match_obj:
                debug("[ImpParser] Couldnt find anything else ")
                if code != '':
                    code_seq = code_seq + code
                break
       
            index_newl = 0

            if has_ann == False:
                has_ann = True

            ann = code[match_obj.start():match_obj.end()+index_newl]

            code_seq = code_seq + code[:match_obj.start()]
            
            # Replace the imperative annotation
            if   (ImpAnnotParser.__annot_rt_b_re.search(ann)):
                debug("Found runtime begin imp annotation") 
                if typefile == ICE_CODEFILE_C:
                   code_seq = code_seq + '#pragma moya jit\n{\n'
                elif typefile == ICE_CODEFILE_CXX:
                   code_seq = code_seq + '#pragma moya jit\n{\n'
                elif typefile == ICE_CODEFILE_F:
                   code_seq = code_seq + '!$moya jit\n'

            elif (ImpAnnotParser.__annot_rt_e_re.search(ann)):
                debug("Found runtime end imp annotation") 
                if typefile == ICE_CODEFILE_C:
                    code_seq = code_seq + '}\n'
                elif typefile == ICE_CODEFILE_CXX:
                    code_seq = code_seq + '}\n'
                elif typefile == ICE_CODEFILE_F:
                    code_seq = code_seq + '!$moya end jit\n'
             
            code = code[match_obj.end()+index_newl:]

        debug("Found imperative annotation? %s " % has_ann)
        return code_seq, has_ann
    parser = staticmethod(parser) 


