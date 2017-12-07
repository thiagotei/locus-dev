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

from icelib.util.misc import *;
from icelib.optspace.optspace import *
from frontend.optlang.synyaml.yamlparser import YamlParser
#from icelib.tools.search.searchtool import SearchTool
#from icelib.tools.search.opentuner import OpenTunerTool

#from icelib.parsers import annot_parser
#from icelib.parsers import imp_annot_parser
#from icelib.parsers.tuning_parser import TuningParser
#from icelib.util.globals import *
#from icelib.util.misc import *
#from icelib.util.cmdline_parser import CmdLineParser
#from icelib.transfs.transforms import Transforms
#from icelib.transfs.genCode import GenCode  
#from icelib.util.comb import Combs
#from icelib.util.cmds import Commands
#from icelib.util.readinput import ReadInput
#from icelib.search.opentunertool import OpenTunerTool

#import opentuner

argparser = argparse.ArgumentParser(add_help=True)
#argparser.add_argument('--tuningfile','-t', type=argparse.FileType('r'),
argparser.add_argument('--tuningfile','-t', type=str,
                        required=True,
                       help="Specifies the tuning file.")


#def run(argv):
def run():
    
    args = argparser.parse_args()

    yl = YamlParser(args.tuningfile) 
     
    optuni = yl.parse() 

    #print optuni
    for  op in  optuni:
        print op.getName()
        print op
        #for ops in optuni.getOptSpace(op):
        #for ops in op:
        #    print ops
            #print
    # print optuni
    
    # Get the search tool from optuni
    try:
        stoolname = str(optuni.search.tool)
        #search_class = getDynClass('./icelib/tools/search/opentuner.py', stoolname)
        search_class = getDynClass('icelib.tools.search.'+stoolname.lower(), stoolname)
        se = search_class()
#        module_cl = __import__('icelib.tools.search')
#        my_search_class = getattr(module_cl, )
    except Exception, e:
        print e

     

    # Pass the optuni to the tool
    

    #

