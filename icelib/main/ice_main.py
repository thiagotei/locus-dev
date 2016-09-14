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
from icelib.parsers.tuning_parser import TuningParser
from icelib.util.globals import *
from icelib.util.cmdline_parser import CmdLineParser
#from icelib.transfs.transforms import Transforms
from icelib.transfs.genCode import GenCode  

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
    tp = TuningParser(g.tfile)
    
    tp.getTuningCombinations()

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

    #TODO put an extra loop and do each tuning combination for all files mentioned
    # Idea is get the tags used by the input files 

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

        GenCode.genCode(tp.getTuningMap(), code_seq, srcfile, typefile, g.outres)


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
