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
    def applyBlockTransfs(self, tuning_map, typefile, code_section):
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
#	    elif Transforms.__loop_interchange in keys_map:
#		ret = Transforms.applyInterchange(ret, typefile)
#		del keys_map[Transforms.__loop_interchange]
            else:
                break
        return ret

    # Parameters
    #   loop: is the tuple referring to the loop part of the code  
    #   code: the list of the tuple referring to the whole source code
    #
    def applyLoopTransfs(self, tuning_map, typefile, loop_idx, code, comb_ind, loop_transf_id):
        debug("Started applyLoopTransfs\n " ) 
	keys_map = copy.deepcopy(tuning_map)
        code_local = copy.deepcopy(code) 

	while keys_map:
           if Transforms.__loop_interchange in keys_map:
               code_local = RoseUiuc.loopInterchange(keys_map, typefile, loop_idx, code_local, Transforms.__loop_interchange, comb_ind, loop_transf_id )

           elif Transforms.__loop_unroll in keys_map:
               code_local = RoseUiuc.loopUnroll(keys_map, typefile, loop_idx, code_local, Transforms.__loop_unroll, comb_ind, loop_transf_id)
	   elif Transforms.__loop_stripmine in keys_map:
	       code_local = RoseUiuc.loopStripMine(keys_map, typefile, loop_idx, code_local, Transforms.__loop_stripmine, comb_ind, loop_transf_id);
	   elif Transforms.__loop_tiling in keys_map:
               code_local = RoseUiuc.loopTiling(keys_map, typefile, loop_idx, code_local, Transforms.__loop_tiling, comb_ind, loop_transf_id)
           else:
               break

	   loop_transf_id = loop_transf_id + 1   
           debug("[Transforms][applyLoopTransfs] while... %s" % (code_local) )


	# This loop is over, then remove all 
        # the keys and annotations from this loop tuple.
        code_local[loop_idx] = (code_local[loop_idx][0], code_local[loop_idx][1], False, None) 

	return code_local
	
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
            buf.close()
        except Exception as e:
            exit(str(e), 1, True)
           
        return ret

