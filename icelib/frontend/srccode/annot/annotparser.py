'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent

import re, sys
import logging

#from icelib.ice import ICE #ICE_CODEFILE_C, ICE_CODEFILE_CXX, ICE_CODEFILE_F
import icelib.ice
#from ..srcinterface import SourceCode
from icelib.frontend.srccode.srcinterface import SourceCode
from coderegionannot import CodeRegionAnnot, Annot

log = logging.getLogger('AnnotParser')

class AnnotParser(object):
    ''' THe parser used to extract annotations '''
    
    #get the XPP annotation until the end of the line

    __annot_mod_block = 'block=\w+'
    __annot_mod_endblock = 'endblock'
    __annot_mod_loop = 'loop=\w+'
    __annot_mod_endloop = 'endloop'
    __annot_mod_keys = '\w+=[\w./*]+'
    __annot_begin_f = r'^[ \t]*![ \t]*@ICE[ \t]*('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+'|'\
    +__annot_mod_endloop+')('\
    +__annot_mod_keys+'| |\t)*\n'

    __annot_begin_c = r'^[ \t]*#pragma[ \t]+@ICE[ \t]*('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+'|'\
    +__annot_mod_endloop+')('\
    +__annot_mod_keys+'| |\t)*\n'

    __annot_begin_cxx = __annot_begin_c

    __annot_begin_f_re = re.compile(__annot_begin_f, flags=re.MULTILINE)    
    __annot_begin_c_re = re.compile(__annot_begin_c, flags=re.MULTILINE)    
    __annot_begin_cxx_re = re.compile(__annot_begin_cxx, flags=re.MULTILINE)    
    __annot_block_re = re.compile(__annot_mod_block, flags=re.MULTILINE)
    __annot_endblock_re = re.compile(__annot_mod_endblock, flags=re.MULTILINE)
    __annot_loop_re = re.compile(__annot_mod_loop, flags=re.MULTILINE)
    __annot_endloop_re = re.compile(__annot_mod_endloop, flags=re.MULTILINE)
    __annot_keys_re = re.compile(__annot_mod_keys, flags=re.MULTILINE) 
    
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
    
    def parser(code, typefile, line_no = 1):        
#        code_seq = []
        parsedcode = SourceCode()
       
        FOUND_BLOCK = 1
        FOUND_ENDBLOCK = 2
        FOUND_LOOP = 3
        FOUND_ENDLOOP = 4
      #  FOUND_KEY = 5
        last_ann_found = 0

        while True:
            if typefile == icelib.ice.ICE_CODEFILE_C:
                match_obj = AnnotParser.__annot_begin_c_re.search(code)
            elif typefile == icelib.ice.ICE_CODEFILE_CXX:
                match_obj = AnnotParser.__annot_begin_cxx_re.search(code)
            elif typefile == icelib.ice.ICE_CODEFILE_F:
                match_obj = AnnotParser.__annot_begin_f_re.search(code)
            
            # If could not find the annotation stop parsing this file.
            if not match_obj:
                log.debug("[parser] Couldnt find anything else ")
                if code != '':
#                    code_seq.append((code, line_no, False, None))
                    parsedcode.addCodeRegion(CodeRegionAnnot(code, False, line_no, 0, None ))
                break

       
            index_newl = 0
            # index_newl = code[match_obj.end():].find('\n')
            # print "index %d " % index_newl
            ann = code[match_obj.start():match_obj.end()+index_newl]
            ann_line_no = line_no + code[:match_obj.start()].count('\n')

            #parse the annotation  
            if(AnnotParser.__annot_block_re.search(ann)):
                log.debug("Found block annotation!" ) 
                ann_found = FOUND_BLOCK
                annot_keys = AnnotParser.parserAnnot(ann)
                log.debug("Keys %s",annot_keys) 
            elif(AnnotParser.__annot_loop_re.search(ann)): 
                log.debug("Found loop annotation!")
                ann_found = FOUND_LOOP
                annot_keys = AnnotParser.parserAnnot(ann)
            elif(AnnotParser.__annot_endblock_re.search(ann)):
                log.debug("Found endblock annotation")
                ann_found = FOUND_ENDBLOCK
                if last_ann_found != FOUND_BLOCK:
                    sys.stderr.write("[AnnotParser] ERROR! Found an endblock without an block annotation!\n")
                    sys.exit(1)
            elif(AnnotParser.__annot_endloop_re.search(ann)):
                log.debug("Found endloop annotation")
                ann_found = FOUND_ENDLOOP
                if last_ann_found != FOUND_LOOP:
                    sys.stderr.write("[AnnotParser] ERROR! Found an endloop without an loop annotation\n!")
                    sys.exit(1)
 
         #   elif(AnnotParser.__annot_keys_re.search(ann)):
         #       debug("Found a key annotation")
         #       ann_found = FOUND_KEY
            else:
                sys.stderr.write("[AnnotParser] ERROR! Did not find any annotation!\n")
                sys.stderr.flush()
                sys.exit(1)

            #get the leading non-annotation if that inside a opening block
            if ann_found == FOUND_BLOCK or ann_found == FOUND_LOOP:
                non_ann = code[:match_obj.start()]
                non_annot_line_no = line_no
                
                if non_ann != '':
                    #code_seq.append((non_ann, non_annot_line_no, False, None))
                    parsedcode.addCodeRegion(CodeRegionAnnot(non_ann, False, non_annot_line_no, 0, None))

                #code_ann = ann
                code_ann = ""
            elif ann_found == FOUND_ENDBLOCK or ann_found == FOUND_ENDLOOP:
                code_ann += code[:match_obj.start()]
               # code_seq.append((code_ann, ann_line_no, True, annot_keys))
                parsedcode.addCodeRegion(CodeRegionAnnot(code_ann, True, ann_line_no, 0, annot_keys))

            
            line_no += code[:match_obj.end()].count('\n')
            code = code[match_obj.end()+index_newl:]

            last_ann_found = ann_found
        
        return parsedcode
    parser = staticmethod(parser) 

    # get the attributes of the annotation found and form a dictionary
    def parserAnnot(annotcode):        
        annotAttr = {} 
        matches = AnnotParser.__annot_keys_re.findall(annotcode)
#        print annotcode
        for x in matches:
#            print "Uow %s " % x
            if x != '':
                split2 = re.split('=', x)
                key = split2[0]
                value = split2[1]
                annotAttr[key] = value
        log.debug("[parserAnnot] %s", str(annotAttr))
        ident = None
        itype = None
        if 'loop' in annotAttr:
            ident = annotAttr['loop']
            itype = Annot.LOOP
            del annotAttr['loop']
        elif 'block' in annotAttr:
            ident = annotAttr['block']
            itype = Annot.BLOCK
            del annotAttr['block']
        else:
            log.warning("[parserAnnot] could not find block or loop on the\
                    annotation.",)
        return Annot(ident, itype, annotAttr)
    parserAnnot = staticmethod(parserAnnot)

