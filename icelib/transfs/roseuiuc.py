'''

@author: thiago
'''

import os

from icelib.util.globals import *
from icelib.util.cmds import Commands 
from icelib.util.readinput import ReadInput
from icelib.transfs.tools import Tools

class RoseUiuc(Tools):
    """ Tool to invoke the de executables that implement the 
        transformations using Rose infrastructure.
    """
  
    __file_dir = "." 
    __tmp_file_name = "tmp_rose_output"
    __tmp_file_extension_f = "f90"
    __tmp_file_extension_c = "c"
    __tool_dir = "../tools/rose"

    def __init__(self):
        debug("Init the RoseUiuc tools")

    @staticmethod
    def toolPath(name):
        """Returns the absolute path of the binary based on the transformation necessary. """
        relative_tools_path = os.path.dirname(__file__)+'/'+RoseUiuc.__tool_dir+'/'+name+'/'+name
        abs_tools_path = os.path.abspath(relative_tools_path)
        return abs_tools_path

    @staticmethod
    def loopStripMine(keys_map,type_file, loop_idx, code_local, key_to_stripmine, comb_ind, transf_id):
        
        debug("[RoseUiuc] loopStripMine")

        if keys_map and  'stripmine' in keys_map:
           stripmine_keys_map = keys_map.get('stripmine')

           if stripmine_keys_map and 'loop' in stripmine_keys_map:
               loop = keys_map.get('stripmine').get('loop')
           else:
               exit("[RoseUiuc] not found loop parameter on stripmine transformation.",1, True) 

           if stripmine_keys_map and 'factor' in keys_map.get('stripmine'):
               factor = keys_map.get('stripmine').get('factor')
           else:
               exit("[RoseUiuc] not found combination parameter on stripmine transformation.",1, True) 
        else:
            exit("[RoseUiuc] not found stripmine on the keys.",1, True) 

        debug(RoseUiuc.toolPath('loopStripMine'))
        return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_stripmine '+str(loop)+' '+str(factor), RoseUiuc.toolPath('loopStripMine'), key_to_stripmine, 'stripmine', comb_ind, transf_id)

    @staticmethod
    def loopTiling(keys_map,type_file, loop_idx, code_local, key_to_tiling, comb_ind, transf_id):
        
        debug("[RoseUiuc] loopTiling")

        if keys_map and  'tiling' in keys_map:
           tiling_keys_map = keys_map.get('tiling')

           if tiling_keys_map and 'loop' in tiling_keys_map:
               loop = keys_map.get('tiling').get('loop')
           else:
               exit("[RoseUiuc] not found loop parameter on tiling transformation.",1, True) 

           if tiling_keys_map and 'factor' in keys_map.get('tiling'):
               factor = keys_map.get('tiling').get('factor')
           else:
               exit("[RoseUiuc] not found combination parameter on tiling transformation.",1, True) 
        else:
            exit("[RoseUiuc] not found tiling on the keys.",1, True) 

        debug(RoseUiuc.toolPath('loopTiling'))
        return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_tiling '+str(loop)+' '+str(comb), RoseUiuc.toolPath('loopTiling'), key_to_tiling, 'tiling', comb_ind, transf_id)

    @staticmethod
    def loopInterchange(keys_map,type_file, loop_idx, code_local, key_to_interchange, comb_ind, transf_id):
        
        debug("[RoseUiuc] loopInterchange")

        if keys_map and  'interchange' in keys_map:
           interchange_keys_map = keys_map.get('interchange')

           if interchange_keys_map and 'order' in interchange_keys_map:
               order = keys_map.get('interchange').get('order')
           else:
               exit("[RoseUiuc] not found loop parameter on interchange transformation.",1, True) 

        else:
            exit("[RoseUiuc] not found interchange on the keys.",1, True) 

        debug(RoseUiuc.toolPath('loopInterchange'))
        return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_interchange '+str(order), RoseUiuc.toolPath('loopInterchange'), key_to_interchange, 'interchange', comb_ind, transf_id)
          
    @staticmethod
    def loopUnroll(keys_map,type_file, loop_idx, code_local, key_to_unroll, comb_ind, transf_id):

        debug("[RoseUiuc] loopUnroll")

        if keys_map and  'unroll' in keys_map:
           unroll_keys_map = keys_map.get('unroll')

           if unroll_keys_map and 'loop' in unroll_keys_map:
               loop = unroll_keys_map.get('loop')
           else:
               exit("[RoseUiuc] not found loop parameter on unroll transformation.",1, True) 

           if unroll_keys_map and 'factor' in keys_map.get('unroll'):
               factor = unroll_keys_map.get('factor')
           else:
               exit("[RoseUiuc] not found factor parameter on unroll transformation.",1, True) 
        else:
            exit("[RoseUiuc] not found unroll on the keys.",1, True) 

        return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_unroll '+str(factor)+' '+str(loop), RoseUiuc.toolPath('loopUnroll'), key_to_unroll, 'unroll', comb_ind, transf_id)

    @staticmethod
    def transform(keys_map, type_file, loop_idx, code_local, annot_to_add, binary_path, key_to_exclude, tmp_file_name, comb_ind, transf_id):
        debug(" start", name="RoseUiuc/transform", level=1)

        # change the loop section 
        loop, cur_code_line_no, is_ann, keys_ann = code_local[loop_idx]
        code_local[loop_idx] = (RoseUiuc.applyLoopAnnot(loop, type_file, annot_to_add), cur_code_line_no, is_ann, keys_ann)

        l = [item[0] for item in code_local]

        file_name = RoseUiuc.__tmp_file_name+'-'+tmp_file_name+'-comb-'+str(comb_ind)+'-'+str(transf_id)

        if type_file == ICE_CODEFILE_C:
            file_name = file_name+'.'+RoseUiuc.__tmp_file_extension_c 
        elif type_file == ICE_CODEFILE_F:
            file_name = file_name+'.'+RoseUiuc.__tmp_file_extension_f     

        RoseUiuc.printCodeWithLoopAnnot(l, RoseUiuc.__file_dir+'/'+file_name)

        # run the loop interchange
        std, error = Commands.callCmd(binary_path+' '+RoseUiuc.__file_dir+'/'+file_name  )

        debug("result of runnning:\n\tstd:\n{}\n\terror:\n{}\n-----".format(std,error), name="RoseUiuc/transform", level=4)

        if error != "" and Globals().debug and Globals().debug_level < 4:
            warn("running the roseuiuc returned error msg! -->\n{}\n----".format(error), name="RoseUiuc/transform")

        # read it back and parse  it again in sechtions
        ret = ReadInput.parseTransfFile(RoseUiuc.__file_dir+'/rose_'+file_name, type_file)

        # remove the two temporary files, unless it is debug mode
        if Globals().debug and Globals().debug_level < 3:
            debug("Removing tmp files", name='RoseUiuc', level=1)
            try:
               # remove the tmp file input for rose
               os.remove(RoseUiuc.__file_dir+'/'+file_name)

               # remove the file tmp output of rose already read and parsed.
               os.remove(RoseUiuc.__file_dir+'/rose_'+file_name)

            except Exception, e:
               exit("[RoseUiuc/transform] "+str(e))

        # put back the keys in the structure of the transformed code.
        # this is done to the next loop transformations 
        # on the same loop, see the same keys.
        ret[loop_idx] = (ret[loop_idx][0], ret[loop_idx][1], ret[loop_idx][2] , keys_ann)

        del keys_map[key_to_exclude]
        debug("[RoseUiuc/transform] final keys %s " % (keys_map))

        debug("[RoseUiuc/transform] return %s" % (ret), level=5)
        debug(" end", name="RoseUiuc/transform", level=1)
        
        return ret

    @staticmethod
    def printCodeWithLoopAnnot(code, filename):
        debug("Started printing code with Loop annot: %s \n%s\n" % (filename,code))

        try:
           f = open(filename, 'w')

           for c in code:
              f.write(c)

           f.close()
        except Exception, e:
           exit("printCodeWithLoopAnnot "+ str(e),1, True)

        debug("End printCodeWithLoopAnnot\n")


    @staticmethod
    def applyLoopAnnot(code_section, typefile, val):
        debug("Started applyLoopAnnot\n %s " % (code_section))

        new_code = ""
        if typefile == ICE_CODEFILE_F:
            new_code = new_code + '!$ '+ val +'\n'
        elif typefile == ICE_CODEFILE_C:
            new_code = new_code + '#pragma '+ val + '\n'

        new_code = new_code + code_section

        if typefile == ICE_CODEFILE_F:
           new_code = new_code + '! endlooptransformation\n'
        elif typefile == ICE_CODEFILE_C:
           new_code = new_code + '// endlooptransformation\n'

        return new_code


