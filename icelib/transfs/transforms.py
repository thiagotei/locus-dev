'''

@author: thiago
'''

#import logging, sys, os
import copy
from icelib.util.globals import *
from icelib.util.cmds import Commands
from icelib.util.readinput import ReadInput

class Transforms:
    """A class transformations"""
    
    __transf_altdesc = 'altdesc'
    __transf_runtime = 'runtime'
    __loop_interchange = 'interchange'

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
    def applyLoopTransfs(self, tuning_map, typefile, loop_idx, code):
	keys_map = copy.deepcopy(tuning_map)
        code_local = copy.deepcopy(code) 
	ret = code	
	while keys_map:
	    if Transforms.__loop_interchange in keys_map:
	       # change the loop section 
               loop, cur_code_line_no, is_ann, keys_ann = code_local[loop_idx]
               code_local[loop_idx] = (Transforms.applyLoopAnnot(loop, typefile, 'uiuc_interchange 3 3'), cur_code_line_no, is_ann, keys_ann)	
		
               print "applyLoopAnnot %s\n" % (loop[0])
	       # print out the file
		# TODO get the filename
               file_name = 'blahbleh.c'
               file_dir = '/g/g92/thiago/ICE/ice'
               l = [item for item in code_local]
               print l
	       
               Transforms.printCodeWithLoopAnnot(l, file_dir+'/'+file_name)
            
               # run the loop interchange
               Commands.callCmd('~/ICE/ice/rose/loopInterchange/loopInterchange '+file_dir+'/'+file_name  )
	       
               # read it back and parse  it again in sechtions
               ret = ReadInput.parseSourceFile(file_dir+'/rose_'+file_name, typefile) 
		
	       del keys_map[Transforms.__loop_interchange]
            else:
                break

	return ret
	
    @staticmethod
    def applyAltdesc(code_section, val):
        debug("Started applyAltdesc\n %s " % (code_section)) 
        return Transforms.ReadAltDesc(val)

    @staticmethod
    def printCodeWithLoopAnnot(code, filename):	
        debug("Started printing code with Loop annot: %s \n" % (filename)) 

	try:
	   f = open(filename, 'w')

	   for c in code:
              p_1, p_2, p_3, p_4 = c  
              print p_1
	      f.write(p_1)
	   
           f.close()
	except Exception, e:
           exit("printCodeWithLoopAnnot "+ str(e),1, True)

        debug("End printCodeWithLoopAnnot\n") 


    @staticmethod
    def applyLoopAnnot(code_section, typefile, val):
        debug("Started applyLoopAnnot\n %s " % (code_section)) 
	new_code = ""
	if typefile == ICE_CODEFILE_F:
            new_code = new_code + '!$'+ val +'\n'
        elif typefile == ICE_CODEFILE_C:
            new_code = new_code + '#pragma '+ val + '\n' 
	new_code = new_code + code_section
	return new_code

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

