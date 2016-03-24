'''

@author: thiago
'''

import argparse, sys, re
import glob
import subprocess
from os import listdir
from os.path import isfile, join

from icelib.parsers import annot_parser
from icelib.util.globals import *
from icelib.util.cmdline_parser import CmdLineParser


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

    # list files in the current dir
    my_path = os.getcwd()

    debug("My path is %s " % my_path)
    allfiles = [ join(g.srcdir,f) for f in listdir(g.srcdir) if isfile(join(g.srcdir,f)) ]
    f90files = []
    for f in allfiles:
        if f.count('.') > 0:
            suffix = f[f.rfind('.')+1]
            if suffix.lower() in ['f90', 'fpp', 'f']:
                f90files.append(f)      


    if not len(f90files):
        info("No f90, fpp, f files found!")
        info("### Terminating ICE ### ")
        return
   
    debug("Files found %s." % f90files)

    # create .ice/
    str_ice_dir = "./.ice"
    if os.path.exists(str_ice_dir) and os.path.isdir(str_ice_dir):
        debug("ICE dir exists.")
    else:
        os.makedirs(str_ice_dir)
        debug("ICE dir created.")

    # Structure to save the linkes to all optimized version of files.    
    links_opt = [] 
    
    # go through the files
    for srcfile in f90files:
        has_ann = False
        
        out_filename =  os.path.basename(srcfile) + '.ice'
        debug("Output file is %s" % out_filename)
        info("Processing " + srcfile )
    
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
        debug("len code_seq %d " % len(code_seq))
        #debug("code_seq %s " % code_seq )

        final_code = []
        
        final_code_ann_pos = []
        # go through the code sections and get the regions not annotated 
        for i in range(0, len(code_seq)):
            cur_code, cur_code_line_no, is_ann, keys = code_seq[i]
            if is_ann:
                has_ann = True
                final_code.append([])
                final_code_ann_pos.append(i)
            else:
                final_code.append(cur_code) 
        #################

#        print "len final_ann_pos %d " % len(final_code_ann_pos)
#        print "final_ann_pos %s " % final_code_ann_pos 
#        print "len final_code %d" % len(final_code)

        # generate different options for each transformation.
        for j in range(0, len(final_code_ann_pos)):
            cur_code, cur_code_line_no, is_ann, keys = code_seq[final_code_ann_pos[j]]
            
            ann_id = keys.get("block") if keys.get("block") else keys.get(" loop") 
            debug(" --- Optimizations and Code transformation --- %s " % ann_id)
            # Do altdesc transformations.
            if keys.get("altdesc"):
                altdesc_patt = keys.get("altdesc")
                # append the orignal code as one of the options.
                final_code[final_code_ann_pos[j]].append(cur_code)  
                # append the others in the optimizations files.
                altdesc_files = TransfAltdesc(final_code[final_code_ann_pos[j]], altdesc_patt) 

            # put other key actions here
            else:
                # if no transformation is done just add the original version.
                final_code[final_code_ann_pos[j]].append(cur_code)
                
#        print "len final_code %d" % len(final_code)
#        print final_code
        #################
               
        debug(" --- end parsing annotations --- ")
        
        if has_ann:
            debug(" --- Generating the optimzed files --- ")
            
            #
            # Create a directory under .ice for each file that 
            # will have many transformations. 
            #
            try:
                str_transfile_dir = str_ice_dir + "/" + os.path.splitext(srcfile)[0]
                if os.path.exists(str_transfile_dir) and os.path.isdir(str_transfile_dir):
                    debug("Dir " + str_transfile_dir + " exists.")
                else:
                    debug("Dir " + str_transfile_dir + " created.")
                    os.makedirs(str_transfile_dir)
#                   os.rmdir(str_transfile_dir)
            except Exception as e:
                #del os.rename(srcfile+".bkp", srcfile)
                exit(str(e),1, True)
            #################


            # generate all the combinations for the annotations and their transformations
            comb =  genCombinations(final_code_ann_pos, final_code)   

            #################

            full_path = str_transfile_dir+'/'+out_filename

            # Print the legend
            info("----------")
            info("Legend:")
            info("0 Original")
            for i, f in  enumerate(altdesc_files):
                info("%d %s" % (i+1, f))
                #print i+1, f   
            info("----------")

            cur_links = []
		
            # write all the combinations of the output files.
            for i, c in enumerate(comb):
                info(" --- Generating combination %s --- " % c)

                file_path = full_path+'_v'+str(i)  
                try:
                    f = open(file_path,'w')
                    ann_pos = 0 
                    for i in range(0, len(final_code)):
                        #debug("Final code " + str(i) )


                        if ann_pos < len(final_code_ann_pos) and \
                           i == final_code_ann_pos[ann_pos]:
                           # debug("code " + final_code[i][c[ann_pos]])
                            f.write(final_code[i][c[ann_pos]]) 
                            ann_pos = ann_pos + 1
                        else:
                           # debug("code " + final_code[i])
                            f.write(final_code[i])

                    f.close()

                except Exception, e:
              #del      os.rename(srcfile+".bkp", srcfile)
                    exit(str(e),1, True)
                #    sys.stderr.write("ERROR: could not open file %s to write. %s \n" % (file_path, e)) 
                #    sys.exit(1)
                cur_links.append( (file_path, c) )	
                debug("***Append*** %s %s" % (file_path, c) )	

            debug("Files generated %s %s" % (srcfile, cur_links) )
            links_opt.append( (srcfile, cur_links) ) 

    ########################
    info(" --- Starting Compiling and Executing phase ---")

    if len(links_opt):

        # save timing results of all combinations
        timing_results = {}
	
        debug("All links %s" % links_opt)

        # Gen all combinations of all links for each file.
        comb = genCombinationsV2(links_opt)
    
        # Compile and Execute all the combinations for all files with annotations   
        for c in comb:
            

            # for each file with optimizations in the combinatation
            for srcfile, link  in c: 

                info(" --- Compiling and combining %s %s ---" % (srcfile,
                                                                 link[1]) )
                #print "UOOW links %s %s" % (link[0], link[1])

                try:
                #rename the original file to use the name for the generated ones.
                    os.rename(srcfile, srcfile+".bkp")  
                except Exception as e:
                    exit(str(e),1, True)

                # creat a symlink for each version
                if os.path.islink(srcfile):
                    os.unlink(srcfile)
                debug("Create a symlink %s -> %s " % (srcfile, link[0]))
                os.symlink(link[0] ,srcfile)

            # run the makefile for each verstion
            try:

                p = subprocess.Popen("Make clean all", shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
                output, error_out  = p.communicate()     
                
                debug(output)
                debug(error_out)

                if p.returncode:
                    raise Exception(error_out)

            except Exception as e:
                unwindRename([x[0] for x in c])
              #del  os.rename(srcfile+".bkp", srcfile)
                exit(str(e),1, True)
            
            # run the program and measure time
            try:

                p = subprocess.Popen("time ./run.sh", shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
                output, error_out  = p.communicate()     

                debug(output)
                debug(error_out)

                if p.returncode:
                    raise Exception(error_out)

                time = getTiming(error_out) 
                #key = "" 

                #for p in link:
                #    key = key + str(p[1]) + " "  

                key = str(link[1])
                timing_results[key] = time

            except Exception as e:
                unwindRename([x[0] for x in c])
                #del os.rename(srcfile+".bkp", srcfile)
                exit(str(e),1, True)
                    

            #################
       
            for srcfile, link  in c: 
                # Moving back the original source.
                if os.path.islink(srcfile):
                    os.unlink(srcfile)
                debug("Renaming %s.bkp -> %s " % (srcfile,srcfile))
                os.rename(srcfile+".bkp", srcfile)

            #################

        # print the results for this file
        str_timing = " --- Results:  \n| Version\t|\t Time\t|\n" 
        #for k, v in timing_results.iteritems():
        for k in sorted(timing_results.iterkeys()):
            str_timing = str_timing + "| " + str(k) + "\t|\t "+str(timing_results[k])+"\t|\n"      

        info(str_timing) 
        #################



        #################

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
