'''

@author: thiago
'''

#import logging, sys, os
from icelib.util.globals import *

class Transforms:
    """A class transformations"""
    
    __transf_altdesc = 'altdesc'
    __transf_runtime = 'runtime'

    def __init__(self, i):
        print "Transfs"
        self.i = i
        #pass           

    def applyTransf(self, key, val, typefile, code_section):
        debug("[applyTransf] key %s " % (key))
        ret = ""
        if key == Transforms.__transf_altdesc: 
            ret = Transforms.applyAltdesc(code_section, val)
        elif key == Transforms.__transf_runtime:
            ret = Transforms.applyRuntime(code_section, typefile)
        return ret

    @staticmethod
    def applyAltdesc(code_section, val):
        debug("Started applyAltdesc\n %s " % (code_section)) 
        return Transforms.ReadAltDesc(val)

    @staticmethod
    def applyRuntime(code_section, typefile):
        debug("Started applyRuntime\n %s " % (code_section)) 
        new_code = ""
        if typefile == ICE_CODEFILE_F:
            new_code = new_code + '!$moya specialize\n'
        elif typefile == ICE_CODEFILE_C:
            new_code = new_code + '#pragma moya specialize\n'
        new_code = new_code + code_section 
        return new_code
        #return "applyRuntime very crazy!"

    @staticmethod
    def ReadAltDesc(f):
        try:
            buf = open(f, 'r')
            ret = buf.read()
        except Exception as e:
            exit(str(e), 1, True)
           
        return ret

