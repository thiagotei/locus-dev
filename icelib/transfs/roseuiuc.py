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
    __tmp_file_name = "tmp"
    __tmp_file_extension_f = "f90"
    __tmp_file_extension_c = "c"
    __tmp_file_extension_cxx = "cpp"
    __tool_dir = "../tools/rose"

    def __init__(self):
        debug("Init the RoseUiuc tools")

    @staticmethod
    def toolPath(name):
        """Returns the absolute path of the binary based on the transformation necessary. """
        relative_tools_path = os.path.dirname(__file__)+'/'+RoseUiuc.__tool_dir+'/'+name+'/'+name
        abs_tools_path = os.path.abspath(relative_tools_path)
        return abs_tools_path

    # Parameters:
    #   keys_map: receive the parameteros for the transformation:
    #       Example: {'loop': 3, 'factor': 3}
    @staticmethod
    def loopStripMine(srcfilename, keys_map,type_file, loop_idx, code_local, key_to_stripmine, comb_ind, transf_id):
        
#        debug("init ", name='RoseUiuc/loopStripMine', level=2)

        if keys_map and 'loop' in keys_map:
            loop = keys_map.get('loop')
        else:
            exit("[RoseUiuc] not found loop parameter on stripmine transformation.",1, True) 

        if keys_map and 'factor' in keys_map:
            factor = keys_map.get('factor')
        else:
            exit("[RoseUiuc] not found combination parameter on stripmine transformation.",1, True) 

        debug(" loop {} factor {}".format(loop,factor), name='RoseUiuc/loopStripMine', level=2)
        debug(RoseUiuc.toolPath('loopStripMine'))
        return RoseUiuc.transform(srcfilename, type_file, loop_idx, code_local, 'uiuc_stripmine '+str(loop)+' '+str(factor), RoseUiuc.toolPath('loopStripMine'), key_to_stripmine, 'stripmine', comb_ind, transf_id)

    # Parameters:
    #   keys_map: receive the parameteros for the transformation:
    #       Example: {'loop': 3, 'factor': 3}
    @staticmethod
    def loopTiling(srcfilename, keys_map,type_file, loop_idx, code_local, key_to_tiling, comb_ind, transf_id):
        
#        debug("init ", name='RoseUiuc/loopTiling', level=2)

        if keys_map and 'loop' in keys_map:
            loop = keys_map.get('loop')
        else:
            exit("[RoseUiuc] not found loop parameter on tiling transformation.",1, True) 

        if keys_map and 'factor' in keys_map:
            factor = keys_map.get('factor')
        else:
            exit("[RoseUiuc] not found combination parameter on tiling transformation.",1, True) 

        debug(" loop {} factor {}".format(loop,factor), name='RoseUiuc/loopTiling', level=2)
        debug(RoseUiuc.toolPath('loopTiling'))
        return RoseUiuc.transform(srcfilename, type_file, loop_idx, code_local, 'uiuc_tiling '+str(loop)+' '+str(factor), RoseUiuc.toolPath('loopTiling'), key_to_tiling, 'tiling', comb_ind, transf_id)

    # Parameters:
    #   keys_map: receive the parameteros for the transformation:
    #       Example: {'loop': 3, 'factor': 3}
    @staticmethod
    def loopInterchange(srcfilename, keys_map,type_file, loop_idx, code_local, key_to_interchange, comb_ind, transf_id):
        
#        debug("init ", name='RoseUiuc/loopInterchange', level=2)

        if keys_map and 'order' in keys_map:
            order = keys_map.get('order')
        else:
            exit("[RoseUiuc] not found loop parameter on interchange transformation.",1, True) 

        debug(" order {}".format(order), name='RoseUiuc/loopInterchange', level=2)
        debug(RoseUiuc.toolPath('loopInterchange'))
        return RoseUiuc.transform(srcfilename, type_file, loop_idx, code_local, 'uiuc_interchange '+str(order), RoseUiuc.toolPath('loopInterchange'), key_to_interchange, 'interchange', comb_ind, transf_id)
          
    # Parameters:
    #   keys_map: receive the parameteros for the transformation:
    #       Example: {'loop': 3, 'factor': 3}
    @staticmethod
    def loopUnroll(srcfilename, keys_map,type_file, loop_idx, code_local, key_to_unroll, comb_ind, transf_id):

#        debug("init ", name='RoseUiuc/loopUnroll', level=2)

        if keys_map and 'loop' in keys_map:
            loop = keys_map.get('loop')
        else:
            exit("[RoseUiuc] not found loop parameter on unroll transformation.",1, True) 

        if keys_map and 'factor' in keys_map:
            factor = keys_map.get('factor')
        else:
            exit("[RoseUiuc] not found factor parameter on unroll transformation.",1, True) 

        debug(" loop {} factor {}".format(loop,factor), name='RoseUiuc/loopUnroll', level=2)
        debug(RoseUiuc.toolPath('loopUnroll'))
        return RoseUiuc.transform(srcfilename, type_file, loop_idx, code_local, 'uiuc_unroll '+str(loop)+' '+str(factor), RoseUiuc.toolPath('loopUnroll'), key_to_unroll, 'unroll', comb_ind, transf_id)

    @staticmethod
    def transform(srcfilename, type_file, loop_idx, code_local, annot_to_add, binary_path, key_to_exclude, tmp_file_name, comb_ind, transf_id):
        debug("start comb {} {}".format(comb_ind, transf_id), name="RoseUiuc/transform", level=1)

        # change the loop section 
        loop, cur_code_line_no, is_ann, keys_ann = code_local[loop_idx]
        code_local[loop_idx] = (RoseUiuc.applyLoopAnnot(loop, type_file, annot_to_add), cur_code_line_no, is_ann, keys_ann)

        #l = [item[0] for item in code_local]

        file_name = RoseUiuc.__tmp_file_name+'-'+Globals().suffixinfo+'-comb-'+str(comb_ind)+'-'+str(transf_id)+'-'+tmp_file_name

        if type_file == ICE_CODEFILE_C:
            file_name = file_name+'.'+RoseUiuc.__tmp_file_extension_c 
        elif type_file == ICE_CODEFILE_CXX:
            file_name = file_name+'.'+RoseUiuc.__tmp_file_extension_cxx 
        elif type_file == ICE_CODEFILE_F:
            file_name = file_name+'.'+RoseUiuc.__tmp_file_extension_f     

        #RoseUiuc.printCodeWithLoopAnnot(l, RoseUiuc.__file_dir+'/'+file_name)
        RoseUiuc.printCodeWithLoopAnnot(code_local, loop_idx, type_file, RoseUiuc.__file_dir+'/'+file_name)

        # Look for .dep file
        # If it exists use it appended to rose command
        depcontent = RoseUiuc.readContent(srcfilename, '.dep') 

        str_command = binary_path+' '+depcontent+' '+RoseUiuc.__file_dir+'/'+file_name

        debug("calling rose: {}".format(str_command), name="RoseUiuc/transform", level=1)

        # run the loop interchange
        std, error = Commands.callCmd(str_command)

        debug("result of runnning:\n\tstd:\n{}\n\terror:\n{}\n-----".format(std,error), name="RoseUiuc/transform", level=4)

        if error != "" and Globals().debug and Globals().debug_level < 4:
            warn("running the roseuiuc returned error msg! -->\n{}\n----".format(error), name="RoseUiuc/transform")

        # read it back and parse  it again in sechtions
        ret = ReadInput.parseTransfFile(RoseUiuc.__file_dir+'/rose_'+file_name, type_file)

        if len(ret) != len(code_local): 
            err("comb {} {} - The parsed code resulting from the transformation has wrong length: {}, should be {}.".format(comb_ind, transf_id, len(ret), len(code_local)), name="RoseUiuc/transform")

        # remove the two temporary files, unless it is debug mode
        if not Globals().debug or \
            Globals().debug and Globals().debug_level < 3:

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

        debug("return {}".format(ret), name="RoseUiuc/transform", level=5)
        debug(" end", name="RoseUiuc/transform", level=1)
        
        return ret

    @staticmethod
    def printCodeWithLoopAnnot(code_seq, loop_idx, type_file, filename):
        debug("Init {}\n{}\n".format(filename,code_seq), name="RoseUiuc/printCodeWithLoopAnnot", level=5)

        code = []
        # Make sure that the ICE annotations on the other code parts do not get messed up.
        for idx, c in enumerate(code_seq):
            # TODO remove print idx," ", c 
            if idx == loop_idx:
                code.append(c[0])  
            else:
                orig_code, cur_code_line_no, is_ann, keys_ann = c
                if is_ann:
                    annot_id = '' # annot_id has loop=id or block=id 
                    end_annot = ''

                    if 'loop' in keys_ann:
                        annot_id = 'loop='+keys_ann['loop'] 
                        end_annot = 'endloop'
                    elif 'block' in keys_ann: 
                        annot_id = 'block='+keys_ann['block'] 
                        end_annot = 'endblock'

                    if type_file == ICE_CODEFILE_F:
                        pre_code = '! @ICE '+annot_id+'\n' 
                        post_code = '! @ICE '+end_annot+'\n' 
                    elif type_file == ICE_CODEFILE_C:
                        pre_code = '#pragma @ICE '+annot_id+'\n'  
                        post_code = '#pragma @ICE '+end_annot+'\n'
                    elif type_file == ICE_CODEFILE_CXX:
                        pre_code = '#pragma @ICE '+annot_id+'\n'  
                        post_code = '#pragma @ICE '+end_annot+'\n'
                    else:
                        err("Error type file not identified", name="RoseUiuc/printCodeWithLoopAnnot")

                    newcode = pre_code+orig_code+post_code
                    code.append(newcode) 
                else:
                    code.append(orig_code)

        debug("code reconstruction:\n->\n{}".format(code), name="RoseUiuc/printCodeWithLoopAnnot", level=5)

        try:
           f = open(filename, 'w')

           for c in code:
              f.write(c)

           f.close()
        except Exception, e:
           exit("printCodeWithLoopAnnot "+ str(e),1, True)

        debug("End",  name="printCodeWithLoopAnnot", level=5)


    @staticmethod
    def applyLoopAnnot(code_section, typefile, val):
        debug("Init\n %s " % (code_section),name="applyLoopAnnot", level=5 )

        new_code = ""
        if typefile == ICE_CODEFILE_F:
            new_code = new_code + '!$ '+ val +'\n'
        elif typefile == ICE_CODEFILE_C:
            new_code = new_code + '#pragma '+ val + '\n'
        elif typefile == ICE_CODEFILE_CXX:
            new_code = new_code + '#pragma '+ val + '\n'

        new_code = new_code + code_section

        if typefile == ICE_CODEFILE_F:
           new_code = new_code + '! endlooptransformation\n'
        elif typefile == ICE_CODEFILE_C:
           new_code = new_code + '// endlooptransformation\n'
        elif typefile == ICE_CODEFILE_CXX:
           new_code = new_code + '// endlooptransformation\n'

        return new_code

    @staticmethod
    def readContent(srcfilename, extension):
        debug("Init {} {} .".format(srcfilename, extension), name="readContent", level=3)
        
        result = "" 

        # Extract srcfilename without the extension
        basename = os.path.splitext(srcfilename)[0]

        # Add the extension given
        newname = basename + extension
        try: 
            # Open it to read
            with open(newname, 'r') as infile:
                for line in infile:
                    result = result + line
        except IOError:
            debug("File - {} - not found! Maybe it wasn't necessary.".format(newname), name="roseuiuc/readContent", level=2) 
    
        return result.strip() 
