'''

@author: thiago
'''

import yaml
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

    def getTuningCombinations(self):
        pass         


