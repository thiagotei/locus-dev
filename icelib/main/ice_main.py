'''

@author: thiago
'''

#import adddeps
import argparse, sys, re
#import glob
#import subprocess
#import yaml
#import copy
from os import listdir
from os.path import isfile, join

from icelib.parsers import annot_parser
from icelib.parsers import imp_annot_parser
from icelib.parsers.tuning_parser import TuningParser
from icelib.util.globals import *
from icelib.util.misc import *
from icelib.util.cmdline_parser import CmdLineParser
#from icelib.transfs.transforms import Transforms
from icelib.transfs.genCode import GenCode  
from icelib.util.comb import Combs
from icelib.util.cmds import Commands
from icelib.util.readinput import ReadInput
from icelib.search.opentunertool import OpenTunerTool

import opentuner

STOOL_OPENTUNER = 1
STOOL_ALL_SPACE = 2


def run(argv):
    
    searchTool = STOOL_OPENTUNER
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
    debug(" command options: {0}".format(cmdoptions),'ice_main', level=2)

    ## show values ##
    info ("###    ICE - Illinois Coding Environment    ###")
    info ("Checking folder \"%s\" " % g.srcdir, date=True)
    info ("Output mode {} .".format(Globals().stringOutputMode()))
    info ("Suffix info {} . ".format(Globals().suffixinfo))

    ## Read the tuning file ##
    tp = TuningParser(g.tfile)
    
   # tp.getTuningCombinations()

    # list files in the current dir
    my_path = os.getcwd()

    #Only get all files in g.src_dir if there is no file or set of files specified
    codefiles = []
    if g.srcfiles: 
        allfiles = [num[0] for num in g.srcfiles]
        for f in allfiles:
            suffix = f[f.rfind('.')+1]
            if suffix.lower() in ICE_FORTRAN_SUFFIX:
                codefiles.append((f,ICE_CODEFILE_F))      
            elif suffix in ICE_C_SUFFIX:
                codefiles.append((f,ICE_CODEFILE_C))
            elif suffix in ICE_CXX_SUFFIX:
                codefiles.append((f,ICE_CODEFILE_CXX))
            else:
                info("Unknown file extension")
                return
    else:
        debug("My path is %s " % my_path, name="ice_main", level=2)
        allfiles = [ join(g.srcdir,f) for f in listdir(g.srcdir) if isfile(join(g.srcdir,f)) ]
        for f in allfiles:
            if f.count('.') > 0:
                suffix = f[f.rfind('.')+1]
                if suffix.lower() in ICE_FORTRAN_SUFFIX:
                    codefiles.append((f,ICE_CODEFILE_F))      
                elif suffix in ICE_CXX_SUFFIX:
                    codefiles.append((f,ICE_CODEFILE_CXX))
                elif suffix in ICE_C_SUFFIX:
                    codefiles.append((f,ICE_CODEFILE_C))
                else:
                    info("Unknown file extension")
                    return

    if not codefiles:
        info("No f90, fpp, f, c, cc, cxx, h, hh files found!")
        info("### Terminating ICE ### ")
        return
   
    debug("Files found %s." % codefiles, name="ice_main", level=2)

    # If tuning: on on the tuning file try to use an autotuner (i.e. OpenTuner)
    # or traverse the whole optimization space. 
    if tp.getTuningOption():
    #{
        # The tuning space is divided per annotation
        tuning_space = {}
        size_tuning_space = 0

        # go through the files
        for srcfile, typefile in codefiles:
            
            code_seq = ReadInput.parseSourceFile(srcfile, typefile)

            ann_ids = returnAllAnnots(code_seq) 
        
            print "ann_ids ",srcfile, " : ", ann_ids
        
            for a_id in ann_ids:
                if a_id in tuning_space:
                    err("loop/block {} duplicated.".format(a_id),name="ice_main")
                    #sys.stderr.write("\x1B[00;31m" + "ERROR: loop/block %s duplicated \n" % a_id)
                else:
                    tf_map = tp.getTuningMap()
                    if a_id in tf_map:
                        ann_map = tf_map[a_id]  
                        # Gen all variations of the ann tuning map
                        if searchTool == STOOL_ALL_SPACE:
                            tuning_space[a_id] = TuningParser.getTuningCombinations(ann_map) 
                            size_tuning_space = size_tuning_space + len(tuning_space[a_id]) 
                        elif searchTool == STOOL_OPENTUNER:
                            tuning_space[a_id] = ann_map

        if g.useExternalTimingFunc and \
                module_exists(g.externalTimingModulePath) and \
                function_exists(g.externalTimingModulePath, g.externalTimingFunc):
            info("Using timing function {} from file {}.".format(g.externalTimingFunc,g.externalTimingModulePath))

        #
        # if traverse all space
        #
        if searchTool == STOOL_ALL_SPACE:
        #{ 
            debug("Tuning Space: %s " % tuning_space, level=3)

            info("Tuning space generated. Size %d ." % size_tuning_space)

            # Generate the combinations of tuning maps of all annotations.
            # The tuning_space has them separted per annotation.
            allcombs = []
            for k, v in tuning_space.iteritems():
                allcombs.append(v)
            allcombs = Combs.genCombinations(allcombs)

            info("Combinations of the tuning space size: {} .".format(len(allcombs)))

            debug("Combs of annotations: %s " % allcombs , name="ice_main", level=3)

            ##########
            # if tuning variable is not on just send the tuning file to the genCode.
            # It is up to the guys to see check if it is going to work.

            # External loop get combination from all the ones available, go through the
            # files and execute it. If there are multiple auto-tuning is activated.
            # Otherwise, nothing is done.

            # Check if the goal is to only output the result. 
            if tp.getPrebuildCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:
                Commands.callCmd(tp.getPrebuildCmd())
                 

            # Save the return of all combinations
            resultMetrics = []

            # Save the original result separate   
            origMetric = None

            #
            # Run the original
            # FIXME It assumes that the original has been removed from the allcombs of the search space.
            #
            if tp.measureOriginal(): 
                if tp.getBuildCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:
                    Commands.callCmd(tp.getBuildCmd())

                if tp.getRunCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:

                    origMetric = executeTests(tp.getRunCmd(), g.useExternalTimingFunc, g.externalTimingModulePath, g.externalTimingFunc)

                    info("Result metric for original {} .".format(origMetric),date=True)
       
            comb_ind = 0

            for i_c in allcombs:
                i_annot = 0
                #TODO create an annotated allcombs and reuse it for printing results as well
                cur_map = {}
                for k,v in tuning_space.iteritems(): 
                    cur_map[k] = i_c[i_annot] 
                    i_annot = i_annot + 1

                debug("Current map {}".format(cur_map), name='ice_main', level=3)

                undoList = []

                # Go through the combinations and get on tuning map to be generated.
                # go through the files
                for srcfile, typefile in codefiles:

                    code_seq = ReadInput.parseSourceFile(srcfile, typefile)

                    res = GenCode.genCode(cur_map, code_seq, srcfile, typefile, g.outputmode, comb_ind)

                    if res is not None:
                        undoList.append(res) 
                        
                if tp.getBuildCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:
                    Commands.callCmd(tp.getBuildCmd())

                if tp.getRunCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:

                    metric = executeTests(tp.getRunCmd(), g.useExternalTimingFunc, g.externalTimingModulePath, g.externalTimingFunc)

                    resultMetrics.append(metric)
                    info(" Result metric {} .".format(metric),date=True)

                # Move the files changed to an original state
                if g.outputmode == ICE_OUTPUT_MODE_INPLACE:
                    debug("undoList after each run: %s" % undoList, name="ice_main", level=3) 
                    for ud in undoList:
                        unwindRename(ud[1], ud[0])

                comb_ind = comb_ind + 1

            # Show the n best configurations, default 10
            if g.results > 0 and len(resultMetrics) > 0:
                if len(resultMetrics) != len(allcombs):
                    exit("list of combs and results have different size.", name='ice_main')                                    

                inds = range(len(resultMetrics))
                results_tuple = zip(resultMetrics,allcombs,inds)
            
                if tp.measureOriginal():
                    origToPrint = origMetric
                else:
                    origToPrint = None

                # print out results file
                csvresults_filename = "results_"+ Globals().suffixinfo +".csv"
                printOutResults(origToPrint, results_tuple[:g.results], csvresults_filename)
                info("Generated csv with all results at "+csvresults_filename)
                
                results_tuple_sorted = sorted(results_tuple)

                cur_map_best = {}
                firstMap = True 
                
                info("Configuration Results:") 
                for t in results_tuple_sorted[:g.results]:
                    cur_map = {}
                    i_annot = 0
                    for k,v in tuning_space.iteritems(): 
                        cur_map[k] = allcombs[ t[2] ][ i_annot ] 
                        i_annot = i_annot + 1

                    info("{} {} -> {}".format(t[2],cur_map,t[0])) 

                    if firstMap:
                        cur_map_best = cur_map
                        firstMap = False

                if tp.measureOriginal(): 
                    info("Original time: {} ".format(origMetric))
                info("Best configuration and time: {0[2]} {1} -> {0[0]}".format(results_tuple_sorted[0], cur_map_best))

                #
                # Gen a yaml file out of the best configuration.
                # Only generates it if it best
                #
                besttuning_filename= "tuning_best_"+ Globals().suffixinfo +".yaml"
                if origMetric > results_tuple_sorted[0][0]: 
                    printOutBestConfYaml(cur_map_best, besttuning_filename)

                else:
                    printOutBestConfYaml("#Original configuration has performed best!", besttuning_filename)

                info("Generated best tuning file configuration at "+besttuning_filename)
        
                if g.graph:
                    try:
                        import matplotlib as mpl
                        mpl.use('Agg') # this is used to not be dependent on X to gen graphs
                        import matplotlib.pyplot as plt
                        import numpy as np

                        N = len ( resultMetrics )
                        x = np.arange(1, N+1) 
                        labels = [ str(s-1) for s in x ]
                        y = resultMetrics
                        width = 0.8
                        plt.xticks(rotation=90)
                        plt.title('Results '+Globals().suffixinfo)
                        plt.ticklabel_format(axis='y',style='sci',useOffset=False)
                        plt.xlabel('Code Variations')
                        plt.ylabel('Execution Time')
                        plt.xticks(x + width/2.0, labels)
                        if tp.measureOriginal():
                            plt.hlines(origMetric, width,N+1)
                        bar = plt.bar(x, y, width)

                        graph_filename = './results_graph_'+Globals().suffixinfo+'.png'
                        plt.savefig(graph_filename, format="png" )
                        info("Generated graph is at "+graph_filename)

                    except Exception, e:
                        warn("Could not generate graph! "+str(e),name='ice_main')

        #}
        elif searchTool == STOOL_OPENTUNER: 
        #{
            
            info("OpenTuner starting from ice_main!")

            #
            # Run the baseline versions
            #
            if tp.getBaselineOptions():
                for cc in tp.getBaselineOptions():
                    for param in tp.getBaselineOptions()[cc]["params"]:
                        if tp.getBuildCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:
                            Commands.callCmd(tp.getBuildCmd().format(compiler=cc,params="\""+param+"\""))
        
                        if tp.getRunCmd() and g.outputmode != ICE_OUTPUT_MODE_STDOUT:

                            metric = executeTests(tp.getRunCmd(), g.useExternalTimingFunc, g.externalTimingModulePath, g.externalTimingFunc)

                            info("Baseline result metric compiler {} param {} {} .".format(cc,param,metric),date=True)
            # End run the baseline versions
            ########
   

            argparser_opentu = opentuner.default_argparser()
            #args_opentu = argparser_opentu.parse_args(['--no-dups','--print-search-space-size','--test-limit','55','--parallelism','1','--results-log-details','./log-details'])
            args_opentu = argparser_opentu.parse_args(['--no-dups','--test-limit',str(g.results),'--parallelism','1','--results-log-details','./log-details-'+Globals().suffixinfo+'.txt'])
            #--results-log-details

            if tp.getBuildOptions():
                for cc in tp.getBuildOptions():
                    info("Begin opentuner with compiler {}.".format(cc))
                    opentu = OpenTunerTool(args_opentu, tuning_space, codefiles, g.outputmode, \
                            tp.getRunCmd(), tp.getBuildCmd(), cc, tp.getBuildOptionsParams(cc), g.externalTimingModulePath, g.externalTimingFunc)
                    opentu.main()
                    info("End opentuner with compiler cc={}".format(cc))
            else:
                info("Begin opentuner with compiler {}.".format(cc))
                opentu = OpenTunerTool(args_opentu, tuning_space, codefiles, g.outputmode, \
                        tp.getRunCmd(), tp.getBuildCmd(), None, None, g.externalTimingModulePath, g.externalTimingFunc)
                opentu.main()
                info("End opentuner with compiler cc={}".format(cc))


            #opentu.main(argparser_opentu.parse_args(['--test-limit','5']))
            info("OpenTuner end from ice_main!")
        #}
    #}
    else:
    #{
        for srcfile, typefile in codefiles:

            code_seq = ReadInput.parseSourceFile(srcfile, typefile)

            GenCode.genCode(tp.getTuningMap(), code_seq, srcfile, typefile, g.outputmode, 0)
    #}
    info("### Terminating ICE ### " , date=True)



def returnAllAnnots(code_seq):
    ann_ids = [] 
    for code in code_seq:
        ig1,ig2, is_ann, keys = code
        if is_ann:
            a_id = keys.get("block") if keys.get("block") else keys.get("loop")  
            ann_ids.append(a_id)

    return ann_ids

def executeTests(runcmd, useExternalTimingFunc, externalTimingModulePath, externalTimingFunc):
    std, error = Commands.callCmd(runcmd)

    if error != "" and Globals().debug and Globals().debug_level < 4:
        warn("running the runcmd - {} - returned error msg! -->\n{}\n----".format(runcmd,error), name="ice_main/executeTests")

    debug("result of runnning:\n\tstd:\n{}\n\terror:\n{}\n-----".format(std,error), name="ice_main/executeTests", level=4)

    # Load the function to parse metric (timing) results accordingly to the user's output.
    # Examples are shown in the end of this file.
    if useExternalTimingFunc and \
            module_exists(externalTimingModulePath) and \
            function_exists(externalTimingModulePath, externalTimingFunc):
        import imp
        timing_module = imp.load_source("",externalTimingModulePath)
        timing_func = getattr(timing_module, externalTimingFunc)
        metric = timing_func(std, error)   
    else:
        # Default is to parse output of Unix time command. 
        metric = getTiming(std, error)

    return metric

def getTiming(std, error):
    try:
        m = re.split('\s*', error)
        result = 'N/A' 
        if m and len(m) >= 3:
           result = float(m[2]) 
    except Exception, e:
        err(e, name="ice_main/getTiming")

    return result

def getTimingMatMul(std, error):
    r = re.search('.*Time.*',std)
    m = []
    if r:
       m = re.split('\s*', r.group()) 
    result = 'N/A'
    if m and len(m) >= 3:
       result = float(m[2])

    return result

def printOutBestConfYaml(data, filename):
    import yaml
    with open(filename, 'w') as outfile:
#        print "printOutResults MAMAME"
        outfile.write("---\n")
       # yaml.dump("---", outfile, default_flow_style=False)
        yaml.dump(data, outfile , default_flow_style=False)
       # yaml.dump("...", outfile, default_flow_style=False)
        outfile.write("...\n")

def printOutResults(origMetric, res_tuple, filename):
    with open(filename, 'w') as f:
        f.write("Id,Metric\n")
        if origMetric is not None:
            f.write("Original,{}\n".format(origMetric))
        for t in res_tuple:
            f.write("{},{}\n".format(t[2],t[0]))

