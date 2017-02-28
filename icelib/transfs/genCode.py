'''

@author: thiago
'''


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
    def genCode(tuningMap, code_seq, srcfile, typefile, outres, comb_ind):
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
                    debug("Not found {} in tuningMap!".format(ann_id), name='genCode', level=3 )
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
        # TODO check this loop and see if it works with multiple annotated loops in the same file!!! Why there is a break? why the external loop check? I think this is beacause I was planning to apply multiple loop trasnformations in the same loop, but this is carried out by the applyLoopTransfs. Why there is break after the transf?.
        check = True 
        while check:
            # go through the code sections and transform the LOOP annotated regions 
            ann_loop_last_iter = False
            for idx, code in enumerate(transf_loop_code):
                loop_section, cur_code_line_no, is_ann, keys_ann = code

                if is_ann and keys_ann.get("loop"):
                    ann_id = keys_ann.get("loop")

                    debug(" --- Loop transformation --- %s " % ann_id, name='genCode', level=2)

                    # Priority to the tuning file than to the annotations key words
                    if tuningMap and ann_id in tuningMap:
                        ann_loop_last_iter = True 
                        has_ann_loop = True
                        keys_map = tuningMap[ann_id]
                        debug("Found %s in tuningMap = %s. " % (ann_id, tuningMap[ann_id]), name='genCode', level=3)
                        
                        t = Transforms()
                        transf_loop_code = t.applyLoopTransfs(keys_map, typefile, idx, transf_loop_code, comb_ind, transf_loop_id)
                    
                        break

                    # For now, Not using keywords on the annotation anymore
                    #else:
                    #    keys_map = keys_ann
            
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
            if outres:
                for i in final_code:
                    sys.stdout.write(i);
            elif has_ann_blk or has_ann_loop:
                #file_path = str_transfile_dir+'/'+bkp_filename
                file_path = srcfile+'.bkp'

                # rename the original file to use the name for the generated ones.
                os.rename(srcfile, file_path)

                undoRename = (srcfile, file_path)

                # write the generated file
                f = open(srcfile,'w')
                ann_pos = 0
                for i in range(0, len(final_code)):
                    #debug("Final code " + str(i) )
                    # debug("code " + final_code[i])
                    f.write(final_code[i])
                f.close()

        except Exception, e:
            exit(str(e),1, True)

        debug(" --- end printing out the optimzed file --- ", name='genCode', level=2)
        debug("Finish comb ind {}. {}".format(comb_ind,(undoRename,)), name='genCode', level=1, date=True)

        return undoRename
 
