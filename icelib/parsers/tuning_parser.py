'''

@author: thiago
'''

import yaml
import glob
import copy
from icelib.util.globals import *

class TuningParser:
    """Parser the tuning file"""

    def __init__(self, tuning_file_name):
        debug("[TuningParser] Init")
        self.__prebuildcmd = ''
        self.__compcmd     = ''
        self.__runcmd      = ''
    
        if tuning_file_name:
            try:
                tuning_file = open(tuning_file_name)
                info("Using tuning file %s " % tuning_file_name) 
                self.__tuning_map = yaml.safe_load(tuning_file)

            except Exception, e:
                exit(str(e),1,True)

        if 'prebuildcmd' in self.__tuning_map:
            self.__prebuildcmd = self.__tuning_map['prebuildcmd']
        info("prebuildcmd = %s" % self.__prebuildcmd)

        if 'compcmd' in self.__tuning_map:
            self.__compcmd = self.__tuning_map['compcmd']
        info("compcmd = %s" % self.__compcmd) 

        if 'runcmd' in self.__tuning_map:
            self.__runcmd = self.__tuning_map['runcmd']
        info("runcmd = %s" % self.__runcmd)

    def getTuningMap(self):
        return self.__tuning_map
    
    def getPrebuildCmd(self):
        return self.__prebuildcmd
    
    def getCompCmd(self):
        return self.__compcmd

    def getRunCmd(self):
        return self.__runcmd

    def getTuningCombinations(self):
        dict_of_tuning_variations = {} 
        
        for k, v in self.__tuning_map.iteritems():
            print "%s -> %s" % (k,v)       

            # Check if the value of the key is empty.
            if v is None:
                continue
            
            if k == 'prebuildcmd' or k == 'compcmd' or k == 'runcmd' or k == 'compilers': 
                continue

            dict_of_tuning_variations[k] = []
            if 'altdesc' in v:
                print "Oh yes!!"
                # gen everything
                files = glob.glob(v['altdesc']) 

                for f in files:
                    v_new = copy.deepcopy(v)
                    v_new['altdesc'] = f   
                    dict_of_tuning_variations[k].append(v_new)
            else:
                dict_of_tuning_variations[k].append(v)
                   
        print "----------"
        print dict_of_tuning_variations  
        return dict_of_tuning_variations        
            
