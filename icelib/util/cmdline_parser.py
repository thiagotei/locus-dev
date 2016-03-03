'''

@author: thiago
'''

import os, sys, getopt

# the usage message
USAGE_MSG = '''
Description: compile shell for ICE

Usage: %s [options]  

Options:
    -s, --srcdir Dir with source files, default is .
    -d, --debug Enable debugging output
    -v, --verbose Print extra information
     
''' % os.path.basename(sys.argv[0])


class CmdLineParser:
    
    def __init__(self):
        pass
    
    def parser(self, argv):
        
        cmdoptions = {} 

        try:
            opts, args = getopt.getopt(argv[1:], 's:dv', 
                                       ['srcdir', 'debug', 'verbose'])
            
        except Exception, e:
            sys.stderr.write('ICE command-line error: %s' % e)
            sys.stderr.write(USAGE_MSG + '\n')
            sys.exit(1)
        

        cmdoptions['srcdir'] = '.'
        cmdoptions['debug'] = False
        cmdoptions['verbose'] = False
        cmdoptions['logging'] = False
        for opt, arg in opts:
            if opt in ('-s', '--srcdir'):
                if os.path.isdir(arg) or os.path.isfile(arg): 
                    cmdoptions['srcdir'] = arg
                else:
                    sys.stderr.write('Wrong option! srcdir must be a directory or a file %s\n' % arg)
                    sys.exit(1)
                    
            elif opt in ('-d', '--debug'):
                cmdoptions['debug'] = True   
                
            elif opt in ('-v', '--verbose'):
                cmdoptions['verbose'] = True
                
           
        return cmdoptions
