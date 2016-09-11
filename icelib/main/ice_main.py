'''

@author: thiago
'''

import argparse, sys, re
import glob
import subprocess
import yaml
import copy
from os import listdir
from os.path import isfile, join

from icelib.parsers import annot_parser
from icelib.parsers import imp_annot_parser
from icelib.util.globals import *
from icelib.util.cmdline_parser import CmdLineParser
from icelib.transfs.transforms import Transforms

def run(argv):
    
    anyfile = False
    cmdoptions = {}

    ## ##    
    cmdoptions = CmdLineParser().parser(argv)
    #cmdoptions['debug'] = True 
    #cmdoptions['info'] = True 
   # cmdoptions['verbose'] = True
    #cmdoptions['logging'] = True

    ## Create the Globals module ##
    g = Globals(cmdoptions)
    
    ## show values ##
    info ("###    ICE - Illinois Coding Environment    ###")
    info ("Checking folder %s " % g.srcdir)

    ## Read the tuning file ##
    #tuning_file_name = '1st.yaml'
    tuningMap = {}

#TODO parse the tuning file and extract if it has an tuning, and all the
#structure   
    tuning_file_name = g.tfile

    if tuning_file_name:
        try:
            tuning_file = open(tuning_file_name)
            info("Using tuning file %s " % tuning_file_name) 
            tuningMap = yaml.safe_load(tuning_file)

        except Exception, e:
             exit(str(e),1, True)

    prebuildcmd = ''     
    if 'prebuildcmd' in tuningMap:
        prebuildcmd = tuningMap['prebuildcmd']
    info("prebuildcmd = %s" % prebuildcmd)

    compcmd = 'make'
    if 'compcmd' in tuningMap:
        compcmd = tuningMap['compcmd']
    info("compcmd = %s" % compcmd)

    runcmd = './run.sh'
    if 'runcmd' in tuningMap:
        runcmd = tuningMap['runcmd']
    info("runcmd = %s" % runcmd)
#TODO put all this in a class of tuning file parsed

    # list files in the current dir
    my_path = os.getcwd()

    #Only get all files in g.src_dir if there is no file or set of files specified
    if g.srcfiles: 
        codefiles = g.srcfiles
    else:
        codefiles = []
        debug("My path is %s " % my_path)
        allfiles = [ join(g.srcdir,f) for f in listdir(g.srcdir) if isfile(join(g.srcdir,f)) ]
        for f in allfiles:
            if f.count('.') > 0:
                suffix = f[f.rfind('.')+1]
                if suffix.lower() in ['f90', 'fpp', 'f']:
                    codefiles.append((f,ICE_CODEFILE_F))      
                elif suffix.lower() in ['c', 'cc', 'cxx', 'h', 'hh']:
                    codefiles.append((f,ICE_CODEFILE_C))

    if not codefiles:
        info("No f90, fpp, f, c, cc, cxx, h, hh files found!")
        info("### Terminating ICE ### ")
        return
   
    debug("Files found %s." % codefiles)

    # go through the files
    for srcfile, typefile in codefiles:
        has_ann = False
        
        bkp_filename =  os.path.basename(srcfile) + '.bkp'
        debug("Backup file is %s" % bkp_filename, pre='\n')
        info("Processing " + srcfile)
    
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

        # Parse imperative annotations (i.e. vectorize pragmas, jit begin)
        debug(" ---- parsing imperative annotations ---- ")
        code_imp, has_ann = imp_annot_parser.ImpAnnotParser.parser(srccode,
                                                                   typefile)
        
        debug("code_imp %s " % code_imp)
        
        # Parse nonimperative annotations (i.e. those on the tunning file)
        debug(" ---- parsing nonimperative annotations ---- ")
        code_seq = annot_parser.AnnotParser.parser(code_imp, typefile) 

        debug("len code_seq %d " % len(code_seq))
        #debug("code_seq %s " % code_seq )

        final_code = []
        
        final_code_ann_pos = []
        # go through the code sections and get the regions not annotated 
        for i in range(0, len(code_seq)):
            cur_code, cur_code_line_no, is_ann, keys = code_seq[i]
            if is_ann:
                has_ann = True
                final_code.append("")
                final_code_ann_pos.append(i)
            else:
                final_code.append(cur_code) 
        #################


#        print "len final_ann_pos %d " % len(final_code_ann_pos)
#        print "final_ann_pos %s " % final_code_ann_pos 
#        print "len final_code %d" % len(final_code)

        # generate different options for each transformation.
        for j in range(0, len(final_code_ann_pos)):
            cur_code, cur_code_line_no, is_ann, keys_ann = code_seq[final_code_ann_pos[j]]
            
            ann_id = keys_ann.get("block") if keys_ann.get("block") else keys_ann.get("loop") 

# TODO call the transf class and apply everything from the tuning file
            debug(" --- Optimizations and Code transformation --- %s " % ann_id)

            # Priority to the tuning file than to the annotations key words
            if ann_id in tuningMap:
                #keys_map = copy.deepcopy(tuningMap[ann_id])
                keys_map = tuningMap[ann_id]
                debug("Found %s in tuningMap = %s. " % (ann_id, tuningMap[ann_id]) )
            else:
                #keys_map = copy.deepcopy(keys_ann)
                keys_map = keys_ann

            applied_key = False
            final_code[final_code_ann_pos[j]] = cur_code

            t = Transforms()
            print keys
            final_code[final_code_ann_pos[j]] = t.applyAllTransfs(keys_map, typefile, final_code[final_code_ann_pos[j]])

#            for k, v in keys.iteritems(): 
#                ret_aa = t.applyTransf(k, v, typefile, final_code[final_code_ann_pos[j]])
#                final_code[final_code_ann_pos[j]] = ret_aa
#                debug("Ret applyTransf %s key %s val %s" %(ret_aa, k, v))

            # Go over a copy of the keys and 
            # remove the keys as they are applied.
            # This is done to give precedence 
            # to altdesc over the others annotations.
#            while keys:
#                
#                 # Do altdesc transformations.
#                if 'altdesc' in keys:
#
#                    altdesc_patt = keys['altdesc']
#
#                    # open the altdesc file
#                    # add the alternative description to the final code.  
#                    final_code[final_code_ann_pos[j]] = ReadAltDesc(altdesc_patt) 
#
#                    applied_key = True 
#
#                    del keys['altdesc']
#                    debug(" Applied Altdesc")
#
#                elif 'runtime' in keys: 
#
#                    debug(" runtime annotation ")
#               
#                    new_code = ""
#                    if typefile == ICE_CODEFILE_F:
#                            new_code = new_code + '!$moya specialize\n'
#                    elif typefile == ICE_CODEFILE_C:
#                            new_code = new_code + '#pragma moya specialize\n'
#                    new_code = new_code + final_code[final_code_ann_pos[j]]
#
#                    # append the replace code 
#                    final_code[final_code_ann_pos[j]] = new_code 
#
#                    applied_key = True 
#
#                    del keys['runtime']
#                    debug(" Applied Runtime")
#
#                else:
#                    break

                # put other key actions here

           # if applied_key == False:
                # if no transformation is done just add the original version.
           #     final_code[final_code_ann_pos[j]] = cur_code
           #     debug(" Applied Nothing")
                        
                
#        print "len final_code %d" % len(final_code)
#        print final_code
        #################
               
        debug(" --- end parsing annotations --- %s " % has_ann)
   
        if has_ann:
            debug(" --- Generating the optimzed file --- ")
            
            try:
                if g.outres:
                   #TODO print everything 
                    for i in final_code:
                        sys.stdout.write(i);
                else:
                    #file_path = str_transfile_dir+'/'+bkp_filename 
                    file_path = srcfile+'.bkp' 

                    # rename the original file to use the name for the generated ones.
                    os.rename(srcfile, file_path)  
                        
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

    info("### Terminating ICE ### " )

def TransfAltdesc(transf_list, pattern):
    # find all files with the pattern
    files = glob.glob(pattern)
    
    # read the files and add to the transf_list
    debug("[TransfAltdesc] " + str(files)) 
    for f in files:
        try:
            buf = open(f,'r')

            transf_list.append(buf.read())
            
        except Exception as e:
            exit(str(e), 1, True)
    return files

def ReadAltDesc(f):
    try:
        buf = open(f, 'r')
        ret = buf.read()
    except Exception as e:
        exit(str(e), 1, True)
       
    return ret

def unwindRename(srcfiles):
    for sf in srcfiles:
        os.rename(sf+".bkp", sf)


def genCombinationsV2(list_variations_tuples):

    result = [[]]
    for s, x in list_variations_tuples:
        t = []
        for y in x:
            for i in result:
                t.append(i+[(s,y)])
        result = t
    
    debug("[genCombinationsV2] %s " % result)
    return result
   



def genCombinations(list_pos, list_variations):
    variations = [] 
    # form the the arrays
    for p in list_pos:
        variations.append(range(0,len(list_variations[p]))) 

    result = [[]]
    for x in variations:
        t = []
        for y in x:
            for i in result:
                t.append(i+[y])
        result = t
    
    debug("[genCombinations] %s " % result)
    return result

def getTiming(output):
    m = re.split('\s*', output)
    result = 'N/A' 
    if m and len(m) >= 3:
       result = m[2] 

    return result
