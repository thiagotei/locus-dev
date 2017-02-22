'''

@author: thiago
'''

import os, sys, getopt

from globals import ICE_CODEFILE_F,ICE_CODEFILE_C,exit

# the usage message
USAGE_MSG = '''
Description: ICE

Usage: %s [-t <file>] [-s /path/to/dir] [-E] [-d <level>] [-v] [srcfiles ...] 

Options:
    -t, --tuningfile <file> 
            Specifies the tuning file.

    -s, --srcdir <path>
            Only enable when no srcfiles are provided. Dir with source files, default is .

    -E, --outres 
            Output the results to stdout.

    -d, --debug <level>
            Enable debugging level output. Min level 1 and max 5. Default is max.
	    Level above 2 will leave the temporary transformed files.

    -v, --verbose 
            Print extra information.

    -r, --results <n>
            Number of the sorted results to print out from
	    the tuning process (tuning must be activated on
	    the tuning file). Default is 0.

    -g, --graph 
            Generate a graph with ALL the results. It is ONLY
        activated if the --results option is also used.

    -f, --tfunc <pathtofile>:<funcname>
            Accepts user-made function to parse the output of the
        execution in order to sort the best combinations for the chosen metric.

obs: when --srdir or srcfiles are provided try to process all files
in the current directory. 
     
''' % os.path.basename(sys.argv[0])


class CmdLineParser:
    
    def __init__(self):
        pass
    
    def parser(self, argv):
        
        cmdoptions = {} 
        srcfiles = []
        
        try:
            opts, remainder = getopt.getopt(argv[1:], 's:Ed:vt:r:gf:', 
                                       ['srcdir', 'outres',  'debug', 'verbose', 'tuningfile', 'results', 'graph', 'tfunc' ])
            
        except Exception, e:
            exit('ICE command-line error: %s\n%s\n'%(e, USAGE_MSG))
        
        cmdoptions['src_dir'] = '.'
        cmdoptions['debug'] = False
        cmdoptions['verbose'] = False
        cmdoptions['logging'] = False
        cmdoptions['tuningfile'] = ''
        cmdoptions['outres'] = False
        cmdoptions['results'] = 0
        cmdoptions['graph'] = False
        cmdoptions['tfunc'] = ''

        for opt, arg in opts:
            if opt in ('-s', '--srcdir'):
                if os.path.isdir(arg) or os.path.isfile(arg): 
                    cmdoptions['src_dir'] = arg
                else:
                    exit('Wrong option! srcdir must be a directory or a file %s\n' % arg)
                    
            elif opt in ('-d', '--debug'):
                if arg >= 1 or arg <= 5:
                    cmdoptions['debug'] = int(arg)   
                else:
                    cmdoptions['debug'] = 5 
    
                #print "[cmdparser] debug "+cmdoptions['debug']

            elif opt in ('-v', '--verbose'):
                cmdoptions['verbose'] = True

            elif opt in ('-t','--tuningfile'):
                if os.path.isfile(arg):
                    cmdoptions['tuningfile'] = arg    
                else:
                    exit('Incorrect parameter %s! tuningfile must be valid file.\n' % arg)

            elif opt in ('-E','--outres'):
                cmdoptions['outres'] = True

    	    elif opt in ('-r','--results'):
	        	if arg >= 0:
		            cmdoptions['results'] = int(arg)
		        else:
		            exit('Incorrect value %s! Tuning results to be printed out cannot be lower than 0.'.format(arg))

    	    elif opt in ('-g','--graph'):
                cmdoptions['graph'] = True

            elif opt in ('-f','--tfunc'):
                cmdoptions['tfunc'] = arg

        #Warn if graph true and results not, there is no graph then:
        if cmdoptions['graph'] == True and cmdoptions['results'] == False:
            sys.stdout.write('WARNING [' + 'CmdLineParser' + ']: ' +  "Graph will not be generated, results must be used.\n") 

        for r in remainder:
            if r.count('.') > 0:
                suffix = r[r.rfind('.')+1]
                if suffix.lower() in ['f90', 'fpp', 'f']: 
                    srcfiles.append((r, ICE_CODEFILE_F))
                elif suffix.lower() in ['c', 'cc', 'cxx', 'h', 'hh']:
                    srcfiles.append((r, ICE_CODEFILE_C))

        cmdoptions['src_files'] = srcfiles

        return cmdoptions
