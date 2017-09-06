'''

@author: thiago
'''

#import logging, sys, os
import copy
import re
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

        # For now just fix it
        #
        for i_k in keys_map:
            
            key = i_k.keys()[0]

            #TODO after the search space data structure is improved, this [*+?] should be an attribute and not still in key. 
            k = re.sub(r'(\*|\+)\s*$', '', key)

            if Transforms.__transf_altdesc == k:
                val = i_k[key]
                ret = Transforms.applyAltdesc(ret, val) 
            elif Transforms.__transf_runtime == k:
                val = i_k[key]
                ret = Transforms.applyRuntime(ret, typefile, val)
            else:
                break

        return ret

    # Parameters
    #   loop: is the tuple referring to the loop part of the code  
    #   code: the list of the tuple referring to the whole source code
    #   keys_map: is a list of dictionaries. Each dict is a transformation that can
    # be of the same type. Example: [{'altdesc':'/path/to/file'}, {'stripmine': {'loop': 3, 'factor': 3}}, {'interchange': {'order': '1,3,0,2,4'}}] 
    def applyLoopTransfs(self, srcfilename, keys_map, typefile, loop_idx, code, comb_ind, loop_transf_id):
        debug("Started", name="Transforms/applyLoopTransfs", level=1) 
        code_local = copy.deepcopy(code) 

        for i_k in keys_map:

            key = i_k.keys()[0]

            #TODO after the search space data structure is improved, this [*+?] should be an attribute and not still in key. 
            k = re.sub(r'(\*|\+)\s*$', '', key)

            if Transforms.__loop_interchange == k:
                val = i_k[key] 
                code_local = RoseUiuc.loopInterchange(srcfilename, val, typefile, loop_idx, code_local, Transforms.__loop_interchange, comb_ind, loop_transf_id )

            elif Transforms.__loop_unroll == k:
                val = i_k[key] 
                code_local = RoseUiuc.loopUnroll(srcfilename, val, typefile, loop_idx, code_local, Transforms.__loop_unroll, comb_ind, loop_transf_id)

            elif Transforms.__loop_stripmine == k:
                val = i_k[key] 
                code_local = RoseUiuc.loopStripMine(srcfilename, val, typefile, loop_idx, code_local, Transforms.__loop_stripmine, comb_ind, loop_transf_id);
            elif Transforms.__loop_tiling == k:
                val = i_k[key] 
                code_local = RoseUiuc.loopTiling(srcfilename, val, typefile, loop_idx, code_local, Transforms.__loop_tiling, comb_ind, loop_transf_id)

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
    def applyRuntime(code_section, typefile, keys_map):
        debug("Started", name="applyRuntime", level=2) 

        debug("code_section:\n {} ".format(code_section)) 

        new_code = ""

        #If nothing is provided just moya specialize
        use_specialize = True 
        extras_specialize = ""
        use_declare = False
        extras_declare = ""        
        if keys_map:
            if 'ignore' in keys_map:
                if keys_map['ignore']:
                    ignore_val = keys_map['ignore']
                    if ignore_val == None:
                        err("ignore should provide arguments in Tuning file!", name="Tranforms")  
                    extras_specialize = "ignore("+str(ignore_val)+")"
                    use_specialize = True 
                else:
                    err("ignore should provide arguments in Tuning file!", name="Tranforms")  

            if 'max' in keys_map:
                if keys_map['max']:
                    max_val = keys_map['max']
                    if max_val == None: 
                        err("max should provide a number in Tuning file!", name="Tranforms")  
                    extras_specialize = extras_specialize +  " " + "max("+str(max_val)+")" 
                    use_specialize = True 
                else:
                    err("max should provide a number in Tuning file!", name="Tranforms")  

            if 'allocator' in keys_map:
                allocator_val = "allocator"
                if keys_map['allocator']:
                    if keys_map['allocator'] == None:
                        err("allocator should provide True or False in Tuning file!", name="Tranforms")  
                    if keys_map['allocator'] == True:
                        extras_declare = allocator_val
                        use_specialize = False
                        use_declare = True
                else:
                    err("allocator should provide True or False in Tuning file!", name="Tranforms")  

            if 'memsafe' in keys_map:
                memsafe_val = "memsafe"
                if keys_map['memsafe']: 
                    if keys_map['memsafe'] == None:
                        err("memsafe should provide True or False in Tuning file!", name="Tranforms")  
                    if keys_map['memsafe'] == True:
                        extras_declare = extras_declare + " " + memsafe_val
                        use_specialize = False
                        use_declare = True
                else:
                    err("memsafe should provide True or False in Tuning file!", name="Tranforms")  

            if 'noanalyze' in keys_map:
                noanalyze_val = "noanalyze"
                if keys_map['noanalyze']: 
                    if keys_map['noanalyze'] == None:
                        err("noanalyze should provide True or False in Tuning file!", name="Tranforms")  
                    if keys_map['noanalyze'] == True:
                        extras_declare = extras_declare + " " + noanalyze_val 
                        use_specialize = False
                        use_declare = True
                else:
                    err("noanalyze should provide True or False in Tuning file!", name="Tranforms")  


        if typefile == ICE_CODEFILE_F:
            if use_specialize:
                new_code = new_code + '!$moya specialize '+extras_specialize+'\n'
            if use_declare:
                new_code = new_code + '!$moya declare '+extras_declare+'\n'
#TODO make declare become a new annotation and add to the code, and add 
        elif typefile == ICE_CODEFILE_C:
            if use_specialize:
                new_code = new_code + '#pragma moya specialize '+extras_specialize+'\n'
            if use_declare:
                new_code = new_code + '#pragma moya declare '+extras_declare+'\n'
        elif typefile == ICE_CODEFILE_CXX:
            if use_specialize:
                new_code = new_code + '#pragma moya specialize '+extras_specialize+'\n'
            if use_declare:
                new_code = new_code + '#pragma moya declare '+extras_declare+'\n'

        new_code = new_code + code_section 
        debug("Finish", name="applyRuntime", level=2) 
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

