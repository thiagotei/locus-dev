'''

@author: thiago
'''

import os, sys, getopt

from globals import ICE_CODEFILE_F,ICE_CODEFILE_C

# the usage message
USAGE_MSG = '''
Description: compile shell for ICE

Usage: %s [options] [srcfiles ...] 

Options:
    -t, --tuningfile Specifies the tuning file.
    -s, --srcdir Only enable when no srcfiles are provided. Dir with source files, default is .
    -E, --outres Output the results to stdout.
    -d, --debug Enable debugging output.
    -v, --verbose Print extra information.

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
            opts, remainder = getopt.getopt(argv[1:], 's:Edvt:', 
                                       ['srcdir', 'outres' ,  'debug', 'verbose','tuningfile'])
            
        except Exception, e:
            sys.stderr.write('ICE command-line error: %s' % e)
            sys.stderr.write(USAGE_MSG + '\n')
            sys.exit(1)
        
        cmdoptions['src_dir'] = '.'
        cmdoptions['debug'] = False
        cmdoptions['verbose'] = False
        cmdoptions['logging'] = False
        cmdoptions['tuningfile'] = ''
        cmdoptions['outres'] = False

        for opt, arg in opts:
            if opt in ('-s', '--srcdir'):
                if os.path.isdir(arg) or os.path.isfile(arg): 
                    cmdoptions['src_dir'] = arg
                else:
                    sys.stderr.write('Wrong option! srcdir must be a directory or a file %s\n' % arg)
                    sys.exit(1)
                    
            elif opt in ('-d', '--debug'):
                cmdoptions['debug'] = True   
                
            elif opt in ('-v', '--verbose'):
                cmdoptions['verbose'] = True

            elif opt in ('-t','--tuningfile'):
                if os.path.isfile(arg):
                    cmdoptions['tuningfile'] = arg    
                else:
                    sys.stderr.write('Incorrect parameteri %s! tuningfile must be valid file.\n' % arg)
                    sys.exit(1)

            elif opt in ('-E','--outres'):
                cmdoptions['outres'] = True

        for r in remainder:
            if r.count('.') > 0:
                suffix = r[r.rfind('.')+1]
                if suffix.lower() in ['f90', 'fpp', 'f']: 
                    srcfiles.append((r, ICE_CODEFILE_F))
                elif suffix.lower() in ['c', 'cc', 'cxx', 'h', 'hh']:
                    srcfiles.append((r, ICE_CODEFILE_C))

        cmdoptions['src_files'] = srcfiles
           
        return cmdoptions
