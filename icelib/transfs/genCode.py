'''

@author: thiago
'''


from icelib.util.globals import *
from icelib.transfs.transforms import Transforms

class GenCode: 
    """Generate one file based on tuning file instructions """


    def __init__(self):
        debug("[GenCode] Init")

    @staticmethod
    def genCode(tuningMap, code_seq, srcfile, typefile, outres):
        debug("[genCode] Start")
        
        final_code = []
        final_code_ann_pos = []
        has_ann = False

        # TODO merge the two following loops and create a routine for it?
        # go through the code sections and get the regions not annotated
        for idx, code in enumerate(code_seq):
            cur_code, cur_code_line_no, is_ann, keys = code
            if is_ann:
                has_ann = True
                final_code.append("")
                final_code_ann_pos.append(idx)
            else:
                final_code.append(cur_code)
        #################       
            
        for idx in final_code_ann_pos:
            cur_code, cur_code_line_no, is_ann, keys_ann = code_seq[idx]

            ann_id = keys_ann.get("block") if keys_ann.get("block") else keys_ann.get("loop")

            debug(" --- Optimizations and Code transformation --- %s " % ann_id)

            # Priority to the tuning file than to the annotations key words
            if ann_id in tuningMap:
                keys_map = tuningMap[ann_id]
                debug("Found %s in tuningMap = %s. " % (ann_id, tuningMap[ann_id]) )
            else:
                keys_map = keys_ann

            applied_key = False
            final_code[idx] = cur_code

            t = Transforms()
            final_code[idx] = t.applyAllTransfs(keys_map, typefile, final_code[idx])

#        print "len final_code %d" % len(final_code)
#        print final_code
        #################

        debug(" --- end parsing annotations --- %s " % has_ann)

        undoRename = None

        if has_ann:
            debug(" --- Generating the optimzed file --- ")

            try:
                if outres:
                    for i in final_code:
                        sys.stdout.write(i);
                else:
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

        debug("[genCode] Finish %s" % (undoRename,))

        return undoRename
 
