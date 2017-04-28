'''

@author: thiago
'''

import string

from icelib.util.globals import *
from icelib.transfs.transforms import Transforms

class GenCode: 
    """Generate one file based on tuning file instructions """


    def __init__(self):
        debug("[GenCode] Init")

    # Obs: the tuning_map contains transformations to all the loop ids and block id.
    # It is a dict of a list of dicts. The key for the first dict is the loop id or block id. 
    # The key for the 2nd dict is the transformation to be applied. So, in the list of dicts, 
    # different dicts with the same key can coexist which means that same transformation can be applied many times. 
    # Example of tuning_map received here with loop ids, matmul and matmulRepeat:
    # {'matmul': [{'stripmine': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}], 'matmulRepeat': [{'unroll': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}]}
    @staticmethod
    def genCode(tuningMap, code_seq, srcfilename, typefile, outputmode, comb_ind):
        debug(" --------- ", name='genCode', level=1)
        debug("Start - comb ind {}".format(comb_ind), name='genCode', level=1, date=True)
        
        transf_block_code = []
        has_ann_blk = False
        has_ann_loop = False

        # go through the code sections and transform the BLOCK annotated regions 
        # BLOCK annotations have precedence
        for idx, code in enumerate(code_seq):
            cur_code, cur_code_line_no, is_ann, keys_ann = code
            if is_ann and keys_ann.get("block"):
        
                ann_id = keys_ann.get("block")

                debug(" --- Block transformation --- %s " % ann_id, name='genCode', level=2)

                # Priority to the tuning file than to the annotations key words
                if tuningMap and ann_id in tuningMap:
                    has_ann_blk = True
                    keys_map = tuningMap[ann_id]
                    debug("Found {} in tuningMap = {}.".format(ann_id, keys_map), name='genCode', level=3 )

                    t = Transforms()
                    transf_block_code.append((t.applyBlockTransfs(keys_map, typefile, cur_code), cur_code_line_no, is_ann, keys_ann)) 
                else:
                    # If the tuning file does not have the annotation id, does nothing.
                    warn("Found annotation {} but no match on the optimization file.".format(ann_id), name='genCode')
                    transf_block_code.append((cur_code, cur_code_line_no, is_ann, keys_ann))


                # For now, Not using keywords on the annotation anymore
                #else:
                #   keys_map = keys_ann

            else:
                transf_block_code.append((cur_code, cur_code_line_no, is_ann, keys_ann))

        transf_loop_code = transf_block_code
        
        # Global counter of loop transformations implemented. It's more for debug purposes.
        # For instance, the tmp files used for transfoming codes use it.
        transf_loop_id = 0

        # Apply loop transformations 
        # The following loop is complicated because it needs to deal with n transfromations in m different code regions.
        # The file are modified in all these transformations, however the structure should remain the same. That is
        # why for every set of transformations in ith section and re-reads it, and parse it again. But the annotations should all
        # be left in the same order.
        # Loops that already finished their optimizations
        # Avoiding redoing 
        last_loop_code_opt = -1

        check = True 
        while check:
            # go through the code sections and transform the LOOP annotated regions 
            ann_loop_last_iter = False
            for idx, code in enumerate(transf_loop_code):
                loop_section, cur_code_line_no, is_ann, keys_ann = code

                debug("comb {}: transf_loop_id {} idx {}".format(comb_ind, transf_loop_id, idx),name='genCode', level=4)
                debug("->\n{}".format(code),name='genCode', level=5)

                if idx > last_loop_code_opt and \
                    is_ann and \
                    keys_ann.get("loop"):
                    ann_id = keys_ann.get("loop")

                    debug(" --- Loop transformation --- {} comb {} {}".format(ann_id, comb_ind, transf_loop_id), name='genCode', level=2)

                    # Priority to the tuning file than to the annotations key words
                    if tuningMap and ann_id in tuningMap:
                        ann_loop_last_iter = True 
                        has_ann_loop = True
                        keys_map = tuningMap[ann_id]
                        debug("Found %s in tuningMap = %s. " % (ann_id, tuningMap[ann_id]), name='genCode', level=3)
                        
                        t = Transforms()
                        transf_loop_code, transf_loop_id = t.applyLoopTransfs(srcfilename, keys_map, typefile, idx, transf_loop_code, comb_ind, transf_loop_id)
                        last_loop_code_opt = idx
                    
                        break
                    else:
                        warn("Found annotation {} but no match on the optimization file.".format(ann_id), name='genCode')

                    # For now, Not using keywords on the annotation anymore
                    #else:
                    #    keys_map = keys_ann
                    #
            if not ann_loop_last_iter:
                check = False
    
#        print "len transf_loop_code %d" % len(transf_loop_code)
#        print transf_loop_code
        #################

        debug(" --- end transforming annotated code --- BlockAnn: {} LoopAnn: {} ".format(has_ann_blk, has_ann_loop), name='genCode',level=2)

        undoRename = None

        debug(" --- Printing out the optimzed file --- ", name='genCode', level=2)
 
        # final code must be extracted from the tuples.  
        final_code = [c[0] for c in transf_loop_code] 

        try:
            if outputmode == ICE_OUTPUT_MODE_STDOUT:
                for i in final_code:
                    sys.stdout.write(i);
            elif has_ann_blk or has_ann_loop:

                finalSrcFileName = 'undefined' 

                if outputmode == ICE_OUTPUT_MODE_INPLACE: 

                    finalSrcFileName = srcfilename

                    #file_path = str_transfile_dir+'/'+bkp_filename
                    file_path = finalSrcFileName+'.bkp'

                    # rename the original file to use the name for the generated ones.
                    os.rename(finalSrcFileName, file_path)

                    undoRename = (finalSrcFileName, file_path)

                elif outputmode == ICE_OUTPUT_MODE_FILESUFFIX:
                    # This mode printsi out all the transformed files in new files 
                    # with the specified suffix.

                    # Break the string of filename in two by the last dot as separator.
                    # uiuc.matmul.c will return ['uiuc.matmul','c']
                    broke_str = string.rsplit(srcfilename,'.',1)
                    if len(broke_str) == 2:
                        finalSrcFileName = broke_str[0] + Globals().suffixres + "." + broke_str[1]  
                    else:
                        finalSrcFileName = finalSrcFileName + Globals().suffixres
                    
                    debug("Output mode suffix - file name will be {} with suffix - {} -.".format(finalSrcFileName, Globals().suffixres), name='genCode', level=2)

                else:
                    err("Output mode incorrect - {} - !".format(Globals().stringOutputMode()), name='genCode')

                # write the generated file
                f = open(finalSrcFileName,'w')
                ann_pos = 0
                for i in range(0, len(final_code)):
                    #debug("Final code " + str(i) )
                    # debug("code " + final_code[i])
                    f.write(final_code[i])
                f.close()

        except Exception, e:
            exit(str(e),1, True)

        debug(" --- end printing out the optmized file --- ", name='genCode', level=2)
        debug("Finish comb ind {}. output mode {}, undo list {}".format(comb_ind, Globals().stringOutputMode() ,(undoRename,)), name='genCode', level=1, date=True)
        debug(" --------- ", name='genCode', level=1)

        return undoRename
 
