'''

@author: thiago
'''

#import logging, sys, os
import copy
from icelib.util.globals import *
from icelib.util.cmds import Commands
from icelib.util.readinput import ReadInput
from roseuiuc import RoseUiuc

class Transforms:
    """A class transformations"""
    
    __transf_altdesc = 'altdesc'
    __transf_runtime = 'runtime'
    __loop_interchange = 'interchange'
    __loop_unroll = 'unroll'
    __loop_stripmine = 'stripmine'
    __loop_tiling = 'tiling'

    def __init__(self):
#        print "Transfs"
        debug("[Transforms] Init")
#        pass           

    def applyTransf(self, key, val, typefile, code_section):
        debug("[applyTransf] key %s " % (key))
        ret = ""
        if key == Transforms.__transf_altdesc: 
            ret = Transforms.applyAltdesc(code_section, val)
        elif key == Transforms.__transf_runtime:
            ret = Transforms.applyRuntime(code_section, typefile)

    # Go over a copy of the keys and 
    # remove the keys as they are applied.
    # This is done to give precedence 
    # to altdesc over the others annotations.
    # Obs: keys_map is a list of dictionaries. Each dict is a transformation that can
    # be of the same type. Example: [{'altdesc':'/path/to/file'}, {'stripmine': {'loop': 3, 'factor': 3}}, {'interchange': {'order': '1,3,0,2,4'}}] 
    def applyBlockTransfs(self, keys_map, typefile, code_section):
        ret = code_section

        for k in keys_map:
            if Transforms.__transf_altdesc in k:
                val = k[Transforms.__transf_altdesc]
                ret = Transforms.applyAltdesc(ret, val) 
            elif Transforms.__transf_runtime in k:
                ret = Transforms.applyRuntime(ret, typefile)
            else:
                break

        return ret

    # Parameters
    #   loop: is the tuple referring to the loop part of the code  
    #   code: the list of the tuple referring to the whole source code
    #   keys_map: is a list of dictionaries. Each dict is a transformation that can
    # be of the same type. Example: [{'altdesc':'/path/to/file'}, {'stripmine': {'loop': 3, 'factor': 3}}, {'interchange': {'order': '1,3,0,2,4'}}] 
    def applyLoopTransfs(self, keys_map, typefile, loop_idx, code, comb_ind, loop_transf_id):
        debug("Started", name="Transforms/applyLoopTransfs", level=1) 
        code_local = copy.deepcopy(code) 

        for k in keys_map:
            if Transforms.__loop_interchange in k:
                val = k[Transforms.__loop_interchange] 
                code_local = RoseUiuc.loopInterchange(val, typefile, loop_idx, code_local, Transforms.__loop_interchange, comb_ind, loop_transf_id )

            elif Transforms.__loop_unroll in k:
                val = k[Transforms.__loop_unroll] 
                code_local = RoseUiuc.loopUnroll(val, typefile, loop_idx, code_local, Transforms.__loop_unroll, comb_ind, loop_transf_id)

            elif Transforms.__loop_stripmine in k:
                val = k[Transforms.__loop_stripmine] 
                code_local = RoseUiuc.loopStripMine(val, typefile, loop_idx, code_local, Transforms.__loop_stripmine, comb_ind, loop_transf_id);
            elif Transforms.__loop_tiling in k:
                val = k[Transforms.__loop_tiling] 
                code_local = RoseUiuc.loopTiling(val, typefile, loop_idx, code_local, Transforms.__loop_tiling, comb_ind, loop_transf_id)

            else:
                debug("found key - {} - not for loop".format(k), name="Transforms/applyLoopTransfs", level=3)
                #break

            debug("loop index {} while...\n->\n{}".format(loop_transf_id,code_local), name="Transforms/applyLoopTransfs", level=5)
            loop_transf_id = loop_transf_id + 1   

        return code_local, loop_transf_id
    
    @staticmethod
    def applyAltdesc(code_section, val):
        debug(" {} by\n->\n{}".format(val,code_section), name="applyAltdesc", level=4) 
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
            buf.close()
            debug("{}:\n->\n{}".format(f,ret), name="readAltdesc", level=4) 
        except Exception as e:
            exit(str(e), 1, True)
           
        return ret

