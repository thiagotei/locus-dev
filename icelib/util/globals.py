'''

@author: thiago
'''

import logging, sys, os, traceback
from datetime import datetime

ICE_NO_OPT = 0
ICE_OPT_VECT = 1
ICE_OPT_LBREAK = 2

ICE_CODEFILE_C = 0
ICE_CODEFILE_F = 1

class Globals:
    

    class __impl:
        """ Implementation of the singleton interface. """
        
        def __init__(self, cmdoptions={}):
            self.loggers = {}
           
            if 'src_dir' in cmdoptions.keys():
                self.srcdir = cmdoptions['src_dir']
            else:
                self.srcdir = []       # dictionary; keys: input source files; vals: names of output files
            
            if 'outres' in cmdoptions.keys():
                self.outres = cmdoptions['outres']
            else:
                self.outres = False 

            if 'results' in cmdoptions.keys():
                self.results = cmdoptions['results']
            else:
                self.results = 0

            if 'graph' in cmdoptions.keys():
                self.graph = cmdoptions['graph']
            else:
                self.graph = False

            if 'src_files' in cmdoptions.keys():
                self.srcfiles = cmdoptions['src_files']
            else:
                self.srcfiles = []

            if 'tuningfile' in cmdoptions.keys():
                self.tfile = cmdoptions['tuningfile']
            else:
                self.tfile = []       

            if 'external_command' in cmdoptions.keys():
                self.external_command = cmdoptions['external_command']
            else:
                self.external_command = ''    # command line being wrapped (not processed, just passed along)

            # Configure logging
            if 'logging' in cmdoptions.keys():
                self.logging = cmdoptions['logging']
            else:
                self.logging = False 
                
            if 'logger' in cmdoptions.keys():
                thelogger = cmdoptions.getLogger(cmdoptions['logger'])
            else:
                thelogger = logging.getLogger("ICE")
                
            if self.logging:
                if 'logfile' in cmdoptions.keys():
                    self.logfile = cmdoptions['logfile']
                else:
                    self.logfile = 'ice_' + str(os.getpid()) + '.log'
                    thelogger.addHandler(logging.FileHandler(filename=self.logfile))
   
            if 'verbose' in cmdoptions.keys():
                self.verbose = cmdoptions['verbose']
            else:
                self.verbose = False
   
            self.loggers['ICELog'] = thelogger
            
            # Enable debugging
            if 'ice_DEBUG' in os.environ.keys() and os.environ['ICE_DEBUG'] == '1' or 'debug' in cmdoptions.keys(): 
                self.debug = True
                self.loggers['ICELog'].setLevel(logging.DEBUG)
                if 'debug' in cmdoptions.keys():
                    self.debug_level = cmdoptions['debug']
                elif 'ICE_DEBUG_LEVEL' in os.environ.keys():
                    self.debug_level = os.environ['ICE_DEBUG_LEVEL']
                else:
                    self.debug_level = 5
             
            else: 
                self.debug = False
                self.loggers['ICELog'].setLevel(logging.INFO)

            if 'tfunc' in cmdoptions.keys() and cmdoptions['tfunc'] != '':
                self.useExternalTimingFunc = True
                # Split the tfunc <modulename>:<funcname>
                import re
                r = re.split(':',cmdoptions['tfunc'])
                if len(r) != 2:
                    err("Wrong format - {} - for the timing <file:function>!".format(cmdoptions['tfunc']), name="globals/init")

                self.externalTimingModulePath = r[0] 
                self.externalTimingFunc = r[1]

                if not os.path.isfile(self.externalTimingModulePath):
                    err('File - {} - to the timing function is not valid!\n'.format(self.externalTimingModulePath))

                if self.debug and 4 <= self.debug_level:
                    sys.stdout.write("DEBUG [globals/init] timing file {} and function {}.\n".format(self.externalTimingModulePath,self.externalTimingFunc))
            else:
                self.useExternalTimingFunc = False
                self.externalTimingModulePath = '' 
                self.externalTimingFunc = ''

                
    __single = None
    
    def __init__(self, cmdoptions={}):
        if Globals.__single is None:
            Globals.__single = Globals.__impl(cmdoptions)
    
    def __call__(self):
        return self

    def __getattr__(self,attr):
        """ Delegate access to implementation """
        return getattr(self.__single, attr)

    def __setattr__(self, attr, value):
        """ Delegate access to implementation """
        return setattr(self.__single, attr, value)

""" 
Various error-handling related miscellaneous
"""

def err(errmsg='', name='', errcode=1, doexit=True, pre='', post=''):
    if len(name) > 0:
        sys.stdout.write(pre + 'ERROR [' + name + ']: ' + str(errmsg) + post + '\n')
        sys.stdout.flush()
    else:
        sys.stdout.write(pre + 'ERROR : ' + str(errmsg) + post + '\n')
        sys.stdout.flush()

    if Globals().logging:
        Globals().loggers['ICELog'].error(errmsg + '\n' + '\n'.join(traceback.format_stack()))
#    if Globals().debug:
#        traceback.print_stack()
    if doexit: sys.exit(errcode)

def warn(msg='', name='', end = '\n', pre='', post=''):
    if len(name) > 0:
        sys.stdout.write(pre + 'WARNING [' + name + ']: ' + str(msg) + post + end)
    else:
        sys.stdout.write(pre + 'WARNING : ' +  str(msg) + post + end)

    if Globals().logging:
        Globals().loggers['ICELog'].warning(msg)

def info(msg='', end='\n', pre='', post='', logging=True, date=False):
    if date:
        pre = datetime.now().strftime('%Y-%m-%d %H:%M:%S') + " " + pre

    if Globals().verbose or Globals().debug:
        sys.stdout.write(pre + msg + post + end)
    
    if Globals().logging:
        Globals().loggers['ICELog'].info(msg)

def debug(msg='', name='', obj=None, end='\n', pre='', post='', logging=True, level=5, date=False):
#    if not obj: name = ''
#    else: name = obj.__class__.__name__
    if date:
        pre = datetime.now().strftime('%Y-%m-%d %H:%M:%S') + " " + pre

    if Globals().debug and level <= Globals().debug_level:
        if len(name) > 0:
            sys.stdout.write(pre + 'DEBUG [' + name + ']:' + str(msg) + post + end)
        else:
            sys.stdout.write(pre + 'DEBUG :' + str(msg) + post + end)
            
        if Globals().logging:
            Globals().loggers['ICELog'].debug(msg)
        
def exit(msg='',code=1, doexit=True,pre='',post=''): 
    sys.stdout.write(pre + 'ERROR: ' + msg + post + '\n')  
    sys.stdout.flush()
    if Globals().logging:
        Globals().loggers['ICELog'].error(msg)
    if doexit: sys.exit(code)
    
