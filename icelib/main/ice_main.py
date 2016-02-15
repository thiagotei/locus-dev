'''

@author: thiago
'''

import argparse, sys, re
from icelib.parsers import annot_parser
from icelib.util.globals import *
from os import listdir
from os.path import isfile, join


def run(argv):
    
    anyfile = False
    src_files = {} 
    cmdoptions = {}

    ## ##    
  #  cmdoptions = CmdLineParser().parser(argv)
    cmdoptions['debug'] = True 

    ## Create the Globals module ##
    g = Globals(cmdoptions)
    
    ## show values ##
    info ("###    ICE - Illinois Coding Environment    ###")
    
    # list files in the current dir
    my_path = os.getcwd()
    allfiles = [ f for f in listdir(my_path) if isfile(join(my_path,f)) ]
    f90files = []
    for f in allfiles:
        if f.count('.') > 0:
            suffix = f[f.rfind('.')+1]
            if suffix.lower() in ['f90', 'fpp', 'f']:
                f90files.append(f)      

    print f90files
   
    # create .ice/
    str_ice_dir = "./.ice"
    if os.path.exists(str_ice_dir) and os.path.isdir(str_ice_dir):
        debug("ICE dir exists.")
    else:
        os.makedirs(str_ice_dir)
        debug("ICE dir created.")
        
    # go through the files
    for srcfile in f90files:
        has_ann = False
        
        out_filename =  srcfile + '.ice'
        debug("Processing " + srcfile )
    
        # reading the file
        try:
            f = open(srcfile, 'r')
            srccode = f.read()
            f.close()
        except:
            sys.stderr.write("\x1B[00;31m" + "ERROR: could not open and read the file %s " % srcfile)
            sys.exit(1)

        debug(" --- finished reading source file : " + srcfile + " --- ")

         # get annotation
        debug(" --- begin parsing annotations --- ")

        code_seq = annot_parser.AnnotParser.parser(srccode) 
        debug("len code_seq %s " % str(len(code_seq)))
        debug("code_seq %s " % code_seq )

        final_code = []
        # for each annotationi region do the transformations
        for i in range(0, len(code_seq)):
            debug("Code section %s " % str(code_seq[i]))
            cur_code, cur_code_line_no, is_ann, keys = code_seq[i]
            
            if is_ann:
                
                debug(" --- Optimizations and Code transformation --- ")
                has_ann = True
             
                #print keys.get("block")
                # if there is a alternative code, put it in place
                if keys.get("altdesc"):
                    final_code.append("blah")
                else:
                    final_code.append(cur_code )
            
                debug(" --- end opt and code transf --- ")                
            else:
                final_code.append(cur_code)
                
        debug(" --- end parsing annotations --- ")
        
        if has_ann:
            debug(" --- Generate the output file --- ")
            
            #
            # Create a directory under .ice for each file that 
            # will have many transformations. 
            #
            str_transfile_dir = str_ice_dir + "/" + os.path.splitext(srcfile)[0]
            if os.path.exists(str_transfile_dir) and os.path.isdir(str_transfile_dir):
                debug("Removed old " + str_transfile_dir)
                os.rmdir(str_transfile_dir)

            try:
                os.makedirs(str_transfile_dir)

                f = open(str_transfile_dir+'/'+out_filename,'w')
        
                for i in range(0, len(final_code)):
                    debug("Final code " + str(i) )
            
                    debug("code " + final_code[i])
            
                    f.write(final_code[i])
            
                f.close()

            except:
                sys.stderr.write("ERROR: could not open file %s to write. \n" % out_filename) 
                sys.exit(1)
    
    # DONE parse line t  get the key-values and the actions
       
    # for altdesc 
        # create a  tmp dir
        # create a new file with the transf and put them on the tmp dir

    # go to the tmp dir, compile all the version and generate diff binaries

    # run the diff binaries and 

    #    info ("Input source files: %s " % g.src_filenames)

#def parseCmdLine(argv):


    
