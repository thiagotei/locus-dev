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
from icelib.util.comb import Combs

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
    
   # tp.getTuningCombinations()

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

    # If tuning: on on the tuning file try to use an autotuner (i.e. OpenTuner)
    # or traverse the whole optimization space. 
    if tp.getTuningOption():
        
        # The tuning space is divided per annotation
        tuning_space = {}
        size_tuning_space = 0

        # go through the files
        for srcfile, typefile in codefiles:
            
            code_seq = parseSourceFile(srcfile, typefile)

            ann_ids = returnAllAnnots(code_seq) 

            for a_id in ann_ids:
                if a_id in tuning_space:
                    sys.stderr.write("\x1B[00;31m" + "ERROR: loop/block %s duplicated " % a_id)
                    sys.exit(1)
                else:
                    tf_map = tp.getTuningMap()
                    if a_id in tf_map:
                        ann_map = tf_map[a_id]  
                        # Gen all variations of the ann tuning map
                        tuning_space[a_id] = tp.getTuningCombinations(ann_map) 
                        size_tuning_space = size_tuning_space + len(tuning_space[a_id]) 

        info("Tuning space generated. Size %d ." % size_tuning_space)
            # TODO run
        debug("Tuning Space: %s " % tuning_space)

        #
        #
        # if traverse all space
        #
        #

        # Generate the combinations of tuning maps of all annotations.
        # The tuning_space has them separted per annotation.
        allcombs = []
        for k, v in tuning_space.iteritems():
            allcombs.append(v)
        allcombs = Combs.genCombinations(allcombs)

        debug("Combs of annotations: %s " % allcombs )
        
        ##########
        # if tuning variable is not on just send the tuning file to the genCode.
        # It is up to the guys to see check if it is going to work.

        # External loop get combination from all the ones available, go through the
        # files and execute it. If there are multiple auto-tuning is activated.
        # Otherwise, nothing is done.

        # Check if the goal is to only output the result. 
	if tp.getPrebuildCmd() and not g.outres:
            callCmd(tp.getPrebuildCmd())
             
        # Save the return of all combinations
        resultMetrics = []

        for i_c in allcombs:
            i_annot = 0
            cur_map = {}
            for k,v in tuning_space.iteritems(): 
                cur_map[k] = i_c[i_annot] 
                i_annot = i_annot + 1

            debug("Current map %s" % cur_map)

            undoList = []

            # Go through the combinations and get on tuning map to be generated.
            # go through the files
            for srcfile, typefile in codefiles:

                code_seq = parseSourceFile(srcfile, typefile)

                res = GenCode.genCode(cur_map, code_seq, srcfile, typefile, g.outres)

                if res is not None:
                    undoList.append(res) 

	    if tp.getBuildCmd() and not g.outres:
                callCmd(tp.getBuildCmd())

	    if tp.getRunCmd() and not g.outres:
                metric = callCmd(tp.getRunCmd())
                # For these tests the metric is got throuhg the unix time
                # command and the
                # result needs to be parsed.
                metric = getTiming(metric)
                resultMetrics.append(metric)

            # Move the files changed to an original state
            if not g.outres:
                debug("undoList after each run: %s" % undoList) 
                for ud in undoList:
                    unwindRename(ud[1], ud[0])
                
        
        info("Best configuration and time: %s -> %s" %
             (allcombs[resultMetrics.index(min(resultMetrics))],
              min(resultMetrics) ))

            
        #
        #
        #elif Use optenuter:
        #
        #

    else:

        for srcfile, typefile in codefiles:

            code_seq = parseSourceFile(srcfile, typefile)

            GenCode.genCode(tp.getTuningMap(), code_seq, srcfile, typefile, g.outres)

    info("### Terminating ICE ### " )


def callCmd(cmd):
    try:
		#rename the original file to use the name for the generated ones.
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error_out  = p.communicate()

        debug(output)
        debug(error_out)

        if p.returncode:
            raise Exception(error_out)

    except Exception as e:
        exit(str(e),1, True)

    return error_out

# Read and parse the file
def parseSourceFile(srcfile, typefile):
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

    return code_seq

def unwindRename(nameOrig, nameTarget):
    try:
        os.rename(nameOrig, nameTarget)

    except Exception, e:
        exit(str(e),1,True)

def returnAllAnnots(code_seq):
    ann_ids = [] 
    for code in code_seq:
        ig1,ig2, is_ann, keys = code
        if is_ann:
            a_id = keys.get("block") if keys.get("block") else keys.get("loop")  
            ann_ids.append(a_id)

    return ann_ids

#def TransfAltdesc(transf_list, pattern):
#    # find all files with the pattern
#    files = glob.glob(pattern)
#    
#    # read the files and add to the transf_list
#    debug("[TransfAltdesc] " + str(files)) 
#    for f in files:
#        try:
#            buf = open(f,'r')
#
#            transf_list.append(buf.read())
#            
#        except Exception as e:
#            exit(str(e), 1, True)
#    return files
#
#def ReadAltDesc(f):
#    try:
#        buf = open(f, 'r')
#        ret = buf.read()
#    except Exception as e:
#        exit(str(e), 1, True)
#       
#    return ret
#
#def unwindRename(srcfiles):
#    for sf in srcfiles:
#        os.rename(sf+".bkp", sf)
#
#def genCombinationsV2(list_variations_tuples):
#
#    result = [[]]
#    for s, x in list_variations_tuples:
#        t = []
#        for y in x:
#            for i in result:
#                t.append(i+[(s,y)])
#        result = t
#    
#    debug("[genCombinationsV2] %s " % result)
#    return result
#   

def getTiming(output):
    m = re.split('\s*', output)
    result = 'N/A' 
    if m and len(m) >= 3:
       result = m[2] 

    return result
