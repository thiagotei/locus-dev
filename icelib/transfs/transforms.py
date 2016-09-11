'''

@author: thiago
'''

#import logging, sys, os
import copy
from icelib.util.globals import *

class Transforms:
    """A class transformations"""
    
    __transf_altdesc = 'altdesc'
    __transf_runtime = 'runtime'

    def __init__(self):
#        print "Transfs"
#        self.i = i
        debug("[Transforms] Init")
#        pass           

    def applyTransf(self, key, val, typefile, code_section):
        debug("[applyTransf] key %s " % (key))
        ret = ""
        if key == Transforms.__transf_altdesc: 
            ret = Transforms.applyAltdesc(code_section, val)
        elif key == Transforms.__transf_runtime:
            ret = Transforms.applyRuntime(code_section, typefile)
        return ret

    # Go over a copy of the keys and 
    # remove the keys as they are applied.
    # This is done to give precedence 
    # to altdesc over the others annotations.
    def applyAllTransfs(self, tuning_map, typefile, code_section):
        keys_map = copy.deepcopy(tuning_map)
        ret = code_section
        while keys_map:
            if Transforms.__transf_altdesc in keys_map:
                val = keys_map[Transforms.__transf_altdesc]
                ret = Transforms.applyAltdesc(ret, val) 
                del keys_map[Transforms.__transf_altdesc]
            elif Transforms.__transf_runtime in keys_map:
                ret = Transforms.applyRuntime(ret, typefile)
                del keys_map[Transforms.__transf_runtime]
            else:
                break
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

