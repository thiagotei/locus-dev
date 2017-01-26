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
    def loopInterchange(keys_map,type_file, loop_idx, code_local, key_to_interchange):
        
        debug("[RoseUiuc] loopInterchange")
        print keys_map

	debug(RoseUiuc.toolPath('loopInterchange'))
	return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_interchange 3 3', RoseUiuc.toolPath('loopInterchange'), key_to_interchange)
          
    @staticmethod
    def loopUnroll(keys_map,type_file, loop_idx, code_local, key_to_unroll):

        debug("[RoseUiuc] loopUnroll")

	return RoseUiuc.transform(keys_map, type_file, loop_idx, code_local, 'uiuc_unroll 3 2', RoseUiuc.toolPath('loopUnroll'), key_to_unroll)

    @staticmethod
    def transform(keys_map, type_file, loop_idx, code_local, annot_to_add, binary_path, key_to_exclude):
        debug("[RoseUiuc] transform")

        # change the loop section 
        loop, cur_code_line_no, is_ann, keys_ann = code_local[loop_idx]
        code_local[loop_idx] = (RoseUiuc.applyLoopAnnot(loop, type_file, annot_to_add), cur_code_line_no, is_ann, keys_ann)

        l = [item[0] for item in code_local]

	if type_file == ICE_CODEFILE_C:
            file_name = RoseUiuc.__tmp_file_name+'.'+RoseUiuc.__tmp_file_extension_c 
        elif type_file == ICE_CODEFILE_F:
            file_name = RoseUiuc.__tmp_file_name+'.'+RoseUiuc.__tmp_file_extension_f     

        RoseUiuc.printCodeWithLoopAnnot(l, RoseUiuc.__file_dir+'/'+file_name)

        # run the loop interchange
        Commands.callCmd(binary_path+' '+RoseUiuc.__file_dir+'/'+file_name  )

        # read it back and parse  it again in sechtions
        ret = ReadInput.parseTransfFile(RoseUiuc.__file_dir+'/rose_'+file_name, type_file)
        # put back the keys in the structure of the transformed code.
        # this is done to the next loop transformations 
        # on the same loop, see the same keys.
        ret[loop_idx] = (ret[loop_idx][0], ret[loop_idx][1], ret[loop_idx][2] , keys_ann)

        del keys_map[key_to_exclude]
        
        return ret

    @staticmethod
    def printCodeWithLoopAnnot(code, filename):
        debug("Started printing code with Loop annot: %s \n" % (filename))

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


