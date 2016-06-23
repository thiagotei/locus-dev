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

    tuning_file_name = g.tfile

    if tuning_file_name:
        try:
            tuning_file = open(tuning_file_name)
            info("Using tuning file %s " % tuning_file_name) 
            tuningMap = yaml.safe_load(tuning_file)

        except Exception, e:
             exit(str(e),1, True)
    
    premakecmd = ''     
    if 'premakecmd' in tuningMap:
        premakecmd = tuningMap['premakecmd']
    info("premakecmd = %s" % premakecmd)
    
    makecmd = 'make'
    if 'makecmd' in tuningMap:
        makecmd = tuningMap['makecmd']
    info("makecmd = %s" % makecmd)

    runcmd = './run.sh'
    if 'runcmd' in tuningMap:
        runcmd = tuningMap['runcmd']
    info("runcmd = %s" % runcmd)

    # list files in the current dir
    my_path = os.getcwd()

    debug("My path is %s " % my_path)
    allfiles = [ join(g.srcdir,f) for f in listdir(g.srcdir) if isfile(join(g.srcdir,f)) ]
    codefiles = []
    for f in allfiles:
        if f.count('.') > 0:
            suffix = f[f.rfind('.')+1]
            if suffix.lower() in ['f90', 'fpp', 'f']:
                codefiles.append((f,ICE_CODEFILE_F))      
            elif suffix.lower() in ['c', 'cc', 'cxx', 'h', 'hh']:
                codefiles.append((f,ICE_CODEFILE_C))


    if not len(codefiles):
        info("No f90, fpp, f, c, cc, cxx, h, hh files found!")
        info("### Terminating ICE ### ")
        return
   
    debug("Files found %s." % codefiles)

    # create .ice/
    str_ice_dir = my_path+"/.ice"
    if os.path.exists(str_ice_dir) and os.path.isdir(str_ice_dir):
        debug("ICE dir exists.")
    else:
        os.makedirs(str_ice_dir)
        debug("ICE dir created.")

    # Structure to save the linkes to all optimized version of files.    
    links_opt = [] 
    
    # go through the files
    for srcfile, typefile in codefiles:
        has_ann = False
        
        out_filename =  os.path.basename(srcfile) + '.ice'
        debug("Output file is %s" % out_filename)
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
                final_code.append([])
                final_code_ann_pos.append(i)
            else:
                final_code.append(cur_code) 
        #################


#        print "len final_ann_pos %d " % len(final_code_ann_pos)
#        print "final_ann_pos %s " % final_code_ann_pos 
#        print "len final_code %d" % len(final_code)

        altdesc_files = []
    
        # generate different options for each transformation.
        for j in range(0, len(final_code_ann_pos)):
            cur_code, cur_code_line_no, is_ann, keys_ann = code_seq[final_code_ann_pos[j]]
            
            ann_id = keys_ann.get("block") if keys_ann.get("block") else keys_ann.get("loop") 

            debug(" --- Optimizations and Code transformation --- %s " % ann_id)

            # Priority to the tuning file than to the annotations key words
            if ann_id in tuningMap:
                keys = tuningMap[ann_id]
                debug("Found %s in tuningMap = %s. " % (ann_id, tuningMap[ann_id]) )
            else:
                keys = keys_ann

            # Do altdesc transformations.
            if keys.get("altdesc"):

                altdesc_patt = keys.get("altdesc")

                # append the orignal code as one of the options.
                final_code[final_code_ann_pos[j]].append(cur_code)  
                # append the others in the optimizations files.
                altdesc_files.append(
                    TransfAltdesc(final_code[final_code_ann_pos[j]],
                                  altdesc_patt)) 

            elif keys.get("opt") == 'runtime':

                debug("opt runtime annotation ")
           
                new_code = ""
                for line in cur_code.splitlines():
                    if '@ICE' in line:
                        if ' block' in line:
                            if typefile == ICE_CODEFILE_F:
                               new_code = new_code + '!$moya specialize\n'
                            elif typefile == ICE_CODEFILE_C:
                               new_code = new_code + '#pragma moya specialize\n'
                       # elif 'endblock' in line:
                    else:
                        new_code = new_code + line + '\n'

                # append the replace code 
                final_code[final_code_ann_pos[j]].append(cur_code)  
                final_code[final_code_ann_pos[j]].append(new_code)  
                altdesc_files.append(['Runtime'])

#            elif keys.get("opt") == 'enablert':
#                debug(" enable rt annotation ")

#            elif keys.get("opt") == 'disablert':
#                debug(" disabel rt annotation ")

            # put other key actions here
            else:
                # if no transformation is done just add the original version.
                final_code[final_code_ann_pos[j]].append(cur_code)
                altdesc_files.append([])
                
#        print "len final_code %d" % len(final_code)
#        print final_code
        #################
               
        debug(" --- end parsing annotations --- %s " % has_ann)
        
        # Fixing the final_code_ann_pos when there are only 
        # imperative annotations on the source code.
        if has_ann and len(final_code_ann_pos) == 0:
            final_code_ann_pos.append(0)
            cur_code = final_code[0]
            final_code = []
            final_code.append([cur_code])
        #################
    
        if has_ann:
            debug(" --- Generating the optimzed files --- ")
            
            #
            # Create a directory under .ice for each file that 
            # will have many transformations. 
            #
            try:
                str_transfile_dir = str_ice_dir + "/" + srcfile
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

            # combinations with indexes according to the legend 
            legend_comb = copy.deepcopy(comb) 
    
            #################

            full_path = str_transfile_dir+'/'+out_filename

            # This dictionary is for legend each altdesc file should have an unique
            # number
            dict_altdesc_files = {}

            # Print the legend
            info("----------")
            info("Legend:")
            info("0 Original")
 
            # Create the dictionary with altdesc files and ids 
            id = 1
            for l in altdesc_files:
                for f in l:
                    if f not in dict_altdesc_files:
                        dict_altdesc_files[f] = id
                        info("%d %s" % (id, f))
                        id = id + 1

      #      print dict_altdesc_files

            cur_links = []
		
            info(" --- Generating combination ", end='')
            
            # write all the combinations of the output files.
            for i, c in enumerate(comb):

                legend_c = []
                pos = 0
#                print "&&& c = ", c
                for j in c:
                    if j == 0:
                        transl_id = 0 
                    else:
                        transl_id = dict_altdesc_files[altdesc_files[pos][j-1]]
 #                       print "&&&  dic = ", altdesc_files[pos][j-1]

                    legend_c.append(transl_id)
                    pos = pos + 1 


                info(" %s " % legend_c, end='')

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
                cur_links.append( (file_path, legend_c) )	
                debug("***Append*** %s %s" % (file_path, legend_c) , pre='\n')	

            debug("Files generated %s %s" % (srcfile, cur_links), pre='\n')
            links_opt.append( (srcfile, cur_links) ) 

	    info(pre='\n')

    ########################

    if len(links_opt):

        info(" --- Compiling and Executing phase ---", pre="\n")

        # save timing results of all combinations
        timing_results = {}
	
        #debug("All links %s" % links_opt)

        # Gen all combinations of all links for each file.
        comb = genCombinationsV2(links_opt)
    
	    # do a premake run
        if premakecmd: 
            try:
                #rename the original file to use the name for the generated ones.
                p = subprocess.Popen(premakecmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
                output, error_out  = p.communicate()

                debug(output)
                debug(error_out)

            except Exception as e:
                exit(str(e),1, True)


        # Compile and Execute all the combinations for all files with annotations   
        for c in comb:
            
            # for each file with optimizations in the combinatation
            for srcfile, link  in c: 

                debug(" --- Linking %s %s ---" % (srcfile,
                                                                 link[1]) )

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

            info(" %s " % [ str(x1) + " " + str(x2[1])   for x1, x2 in c])

            # run the makefile for each verstion
            try:
                p = subprocess.Popen(makecmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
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

                p = subprocess.Popen(runcmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
                output, error_out  = p.communicate()     

                debug(output)
                debug(error_out)

                if p.returncode:
                    raise Exception(error_out)

                time = getTiming(error_out) 

                key = "" 
                for s, p in c:
                    key = key + str(p[1]) + " "  

                #key = str(link[1])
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
