'''

@author: thiago
'''

import string
import yaml
import glob
import copy
from icelib.util.globals import *
from icelib.util.comb import Combs

class TuningParser:
    """Parser the tuning file"""

    def __init__(self, tuning_file_name):
        debug(" Init - {}".format(tuning_file_name), name="TuningParser", level=1)
        self.__prebuildcmd = ''
        self.__buildcmd     = ''
        self.__runcmd      = ''
        self.__tuning      = ''
        self.__tuning_map  = None
        self.__atLeastOnce    = False
    
        if tuning_file_name:
            try:
                tuning_file = open(tuning_file_name)
                info("Using tuning file: %s " % tuning_file_name) 
                self.__tuning_map = yaml.safe_load(tuning_file)

            except Exception, e:
                exit(str(e),1,True)
        
        if self.__tuning_map:
            if 'prebuildcmd' in self.__tuning_map:
                self.__prebuildcmd = self.__tuning_map['prebuildcmd']
            info("prebuildcmd = %s" % self.__prebuildcmd)

            if 'buildcmd' in self.__tuning_map:
                self.__buildcmd = self.__tuning_map['buildcmd']
            info("buildcmd = %s" % self.__buildcmd) 

            if 'runcmd' in self.__tuning_map:
                self.__runcmd = self.__tuning_map['runcmd']
            info("runcmd = %s" % self.__runcmd)

            if 'tuning' in self.__tuning_map:
                self.__tuning = self.__tuning_map['tuning']
            info("tuning = %s" % self.__tuning)

     def getTuningMap(self):
        return self.__tuning_map
    
    def getPrebuildCmd(self):
        return self.__prebuildcmd
    
    def getBuildCmd(self):
        return self.__buildcmd

    def getRunCmd(self):
        return self.__runcmd
    
    def getTuningOption(self):
        return  self.__tuning

    @staticmethod
    def parseIntRange(inp):
        if isinstance(inp,int): 
            list_values = [inp]
        else:
            list_range = string.split(inp, "..")
            list_values = range(int(list_range[0]),int(list_range[1])+1)

        debug("{}".format(list_values),name="TuningParser/parseIntRange", level=4)

        return list_values

    @staticmethod
    def parseInterchangeRange(inp):
        if inp:
            list_orders = string.split(inp, ";")
            list_orders = filter(None, list_orders) 
        else:
            list_orders = [inp]
             
        debug("{}".format(list_orders),name="TuningParser/parseInterchangeRange", level=2)

        return list_orders

    @staticmethod
    def getTuningCombinations(ann_map):

        # The default so far is *. It generates all permutations of 0 or more if none is give.
        extra = []

        list_variants = []
        list_final_maps = []
        
        debug("Begin ann_map: {}".format(ann_map), name="TuningParser/genComb", level=2)

        # go over the transformations and generate all variations possible for each case
        for i_i_ann in ann_map:
            
            i_ann = i_i_ann
            
            justFirstVariation = False

            # The use of * or + defines if the combinations generated will
            # have the permutations of 0 or more for each transformation or 
            # 1 or more. 1 or more means that each transformations appear at least once
            # in each map. + will generate less combinations thani *.
            # extract * or + in the end of the transformations
            match = re.search('(\w+)\s*(\*|\+)\s*$', i_i_ann)
            if match:
                i_ann = match.groups(1)
                if match.groups(2) == '*':
                    extra = []
                    debug("Found a star! {}".format(match.groups), name="TuningParser/genComb", level=3)
                elif match.groups(2) == '+':
                    extra = [None]
                    debug("Found a plus! {}".format(match.groups), name="TuningParser/genComb", level=3)
                elif match.groups(2) == '?':
                    extra = []
                    justFirstVariation = True
                    debug("Found a question mark! {}".format(match.groups), name="TuningParser/genComb", level=3)


            debug("Extra is {} .".format(extra), name="TuningParser/genComb", level=3)

            if 'runtime' in i_ann:
                l_rt = extra+['']
                list_variants.append(l_rt)

            elif 'altdesc' in i_ann:
                l_ad = glob.glob(i_ann['altdesc'])
                if justFirstVariation and l_ad:
                    list_variants.append(extra+l_ad[0])
                else:
                    list_variants.append(extra+l_ad)

            elif 'unroll' in i_ann:
                if 'factor' in i_ann['unroll'] and 'loop' in i_ann['unroll']:  
                    l_unroll = TuningParser.parseIntRange(i_ann['unroll']['factor']) 
                    if justFirstVariation and l_unroll:
                        list_variants.append(extra+l_unroll[0])
                    else:
                        list_variants.append(extra+l_unroll)
                else:
                    err("Tuning file wrong format! Unroll should have a factor and loop field.")  

            elif 'interchange' in i_ann:
                if 'order' in i_ann['interchange']:  
                    #list_variants.append(extra+[str(i_ann['interchange']['order'])])
                    l_interchange = TuningParser.parseInterchangeRange(i_ann['interchange']['order'])
                    if justFirstVariation and l_interchange:
                        list_variants.append(extra+l_interchange[0])
                    else:
                        list_variants.append(extra+l_interchange)
                else:
                    err("Tuning file wrong format! Interchange should have a order field.") 

            elif 'stripmine' in i_ann:
                if 'factor' in i_ann['stripmine'] and 'loop' in i_ann['stripmine']:  
                    l_stripmine = TuningParser.parseIntRange(i_ann['stripmine']['factor']) 
                    if justFirstVariation and l_stripmine:
                        list_variants.append(extra+l_stripmine[0])
                    else:
                        list_variants.append(extra+l_stripmine)
                else:
                    err("Tuning file wrong format! StripMine should have a factor and loop field.")   

            elif 'tiling' in i_ann:
                if 'factor' in i_ann['tiling'] and 'loop' in i_ann['tiling']:  
                    l_tiling = TuningParser.parseIntRange(i_ann['tiling']['factor']) 
                    if justFirstVariation and l_tiling:
                        list_variants.append(extra+l_tiling[0])
                    else:
                        list_variants.append(extra+l_tiling )
                else:
                    err("Tuning file wrong format! Tiling should have a factor and loop field.")          

        debug('variants: %s'% (list_variants), name='TuningParser',level=4)

        # 
        # Assuming that only on original (or empty) combination
        # has been generated.
        #
        alreadyFoundOriginal = False

        # Gen all the combinations for the current ann_map
        combs = Combs.genCombinations(list_variants)
        debug('combs: %s'% (combs),name='TuningParser',level=4)

        # Go over the combinations and generate new mappings
        for i_comb in combs:
            ann_map_new = []
            for c, a in zip(i_comb,ann_map):
                if c != None:  
                    a_new = copy.deepcopy(a)
                    if 'runtime' in a_new:
                        a_new['runtime'] = None
                    elif 'altdesc' in a_new:
                        a_new['altdesc'] = c
                    elif 'unroll' in a_new:
                        a_new['unroll']['factor'] = c
                    elif 'interchange' in a_new:
                        a_new['interchange']['order'] = c 
                    elif 'stripmine' in a_new:
                        a_new['stripmine']['factor'] = c
                    elif 'tiling' in a_new:
                        a_new['tiling']['factor'] = c

                    ann_map_new.append(a_new)  
            
            theoriginal = False
            # Check if the permutation complete empty was generated.
            # If yes dont keep it going. The original version or the empty configurations
            # should be chosen in optmization file. 
            if not alreadyFoundOriginal:
                theoriginal = True
                for i_a in ann_map_new:
                    if i_a != []:
                        theoriginal = False
                        break

            # Save it to return
            if not theoriginal:
                list_final_maps.append(ann_map_new)
            else:
                alreadyFoundOriginal = True

        debug("End ann_map: {}".format(ann_map), name="TuningParser/genComb", level=2)
        return list_final_maps

