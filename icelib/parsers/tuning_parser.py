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

            # FIXME: temporary variable this should be using the star!!!
            if 'atLeastOnce' in self.__tuning_map:
                self.__atLeastOnce = self.__tuning_map['atLeastOnce']
            info("atLeastOnce = %s" % self.__atLeastOnce)

    def getAtLeastOnce(self):
        return self.__atLeastOnce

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

    def getTuningCombinations(self):
        dict_of_tuning_variations = {} 
        
        for k, v in self.__tuning_map.iteritems():
            #print "%s -> %s" % (k,v)       

            # Check if the value of the key is empty.
            if v is None:
                continue
            
            if k == 'prebuildcmd' or k == 'buildcmd' or k == 'runcmd' or k == 'compilers': 
                continue

            dict_of_tuning_variations[k] = []
            if 'altdesc' in v:
            #    print "Oh yes!!"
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

    def getTuningCombinations(self, ann_map, atLeastOnce=True):
        #
        # atLeastOnce defines if the combinations generated will
        # have the permutations of 0 or more for each transformation or 
        # 1 or more. 1 or more means that each transformations appear at least once
        # in each map. atLeastOnce as True will generate less combinations than
        # atLeastOnce as False.
        #
        if atLeastOnce:
            extra = []
        else:
            extra = [None]

        list_variants = []
        list_final_maps = []
        
        debug("ann_map: {}".format(ann_map), name="TuningParser/genComb", level=5)

        # go over the transformations and generate all variations possible for each case
        for i_ann in ann_map:
            
            if 'runtime' in i_ann:
                l_rt = extra+['']
                list_variants.append(l_rt)

            elif 'altdesc' in i_ann:
                l_ad = glob.glob(i_ann['altdesc'])
                list_variants.append(extra+l_ad)

            elif 'unroll' in i_ann:
                if 'factor' in i_ann['unroll'] and 'loop' in i_ann['unroll']:  
                    l_unroll = TuningParser.parseIntRange(i_ann['unroll']['factor']) 
                    list_variants.append(extra+l_unroll)
                else:
                    err("Tuning file wrong format! Unroll should have a factor and loop field.")  

            elif 'interchange' in i_ann:
                if 'order' in i_ann['interchange']:  
                    #list_variants.append(extra+[str(i_ann['interchange']['order'])])
                    l_interchange = TuningParser.parseInterchangeRange(i_ann['interchange']['order'])
                    list_variants.append(extra+l_interchange)
                else:
                    err("Tuning file wrong format! Interchange should have a order field.") 

            elif 'stripmine' in i_ann:
                if 'factor' in i_ann['stripmine'] and 'loop' in i_ann['stripmine']:  
                    l_stripmine = TuningParser.parseIntRange(i_ann['stripmine']['factor']) 
                    list_variants.append(extra+l_stripmine )
                else:
                    err("Tuning file wrong format! StripMine should have a factor and loop field.")   

            elif 'tiling' in i_ann:
                if 'factor' in i_ann['tiling'] and 'loop' in i_ann['tiling']:  
                    l_tiling = TuningParser.parseIntRange(i_ann['tiling']['factor']) 
                    list_variants.append(extra+l_tiling )
                else:
                    err("Tuning file wrong format! Tiling should have a factor and loop field.")          

        debug('variants: %s'% (list_variants), name='TuningParser',level=4)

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

            # Save it to return
            list_final_maps.append(ann_map_new)

        return list_final_maps


    def getTuningCombinationsOld(self, ann_map, atLeastOnce=True):
#        list_annot_names = ['runtime', 'altdesc']
        
        #
        # atLeastOnce defines if the combinations generated will
        # have the permutations of 0 or more for each transformation or 
        # 1 or more. 1 or more means that each transformations appear at least once
        # in each map. atLeastOnce as True will generate less combinations than
        # atLeastOnce as False.
        #
        if atLeastOnce:
            extra = []
        else:
            extra = [None]

        list_variants = []
        list_final_maps = []
        index_rt = 0
        index_altdes = 0
        index_unroll = 0
        index_interchange = 0
        index_stripmine = 0
        index_tiling = 0

        #if 'altdesc' in ann_map:
        #    list_altdesc_variants = glob.glob(v)

        # Generate a combination of all variants of runtime keyword 
        if 'runtime' in ann_map:
            # None on the list means to disregard runtime,
            # the '' means use runtime, but do not add any value
            # to runtime key
            l_rt = extra+['']
            list_variants.append(l_rt)
            index_altdes = 1
            index_unroll = 1
            index_interchange = 1
            index_stripmine = 1
            index_tiling = 1

        # Generate a combination of all variants of altdesc keyword 
        if 'altdesc' in ann_map:
            l_ad = glob.glob(ann_map['altdesc'])
            list_variants.append(extra+l_ad)
            index_unroll = index_unroll + 1
            index_interchange = index_interchange + 1
            index_stripmine = index_stripmine+ 1
            index_tiling = index_tiling + 1

        if 'unroll' in ann_map:
            if 'factor' in ann_map['unroll'] and 'loop' in ann_map['unroll']:  
                l_unroll = TuningParser.parseIntRange(ann_map['unroll']['factor']) 
                list_variants.append(extra+l_unrol)
            else:
                err("Tuning file wrong format! Unroll should have a factor and loop field.")  
            
            index_interchange = index_interchange + 1
            index_stripmine = index_stripmine+ 1
            index_tiling = index_tiling + 1

        if 'interchange' in ann_map:
            if 'order' in ann_map['interchange']:  
                list_variants.append(extra+[str(ann_map['interchange']['order'])])
            else:
                err("Tuning file wrong format! Interchange should have a order field.") 

            index_stripmine = index_stripmine+ 1
            index_tiling = index_tiling + 1

        if 'stripmine' in ann_map:
            if 'factor' in ann_map['stripmine'] and 'loop' in ann_map['stripmine']:  
                l_stripmine = TuningParser.parseIntRange(ann_map['stripmine']['factor']) 
                list_variants.append(extra+l_stripmine )
            else:
                err("Tuning file wrong format! StripMine should have a factor and loop field.")   

            index_tiling = index_tiling + 1

        if 'tiling' in ann_map:
            if 'factor' in ann_map['tiling'] and 'loop' in ann_map['tiling']:  
                l_tiling = TuningParser.parseIntRange(ann_map['tiling']['factor']) 
                list_variants.append(extra+l_tiling )
            else:
                err("Tuning file wrong format! Tiling should have a factor and loop field.")          

        debug('variants: %s'% (list_variants), name='TuningParser',level=4)

        # Gen all the combinations for the current ann_map
        combs = Combs.genCombinations(list_variants)
        debug('combs: %s'% (combs),name='TuningParser',level=4)

        for i_comb in combs:
            ann_map_new = copy.deepcopy(ann_map)     
            if 'runtime' in ann_map:
                if i_comb[index_rt] == None:
                    del ann_map_new['runtime']  
                elif i_comb[index_rt] == '':
                    ann_map_new['runtime'] = None   

            if 'altdesc' in ann_map:    
                if i_comb[index_altdes] == None:
                    del ann_map_new['altdesc']
                else:
                    ann_map_new['altdesc'] = i_comb[index_altdes]

            if 'unroll' in ann_map:
                if i_comb[index_unroll] == None:
                    del ann_map_new['unroll']
                else:
                    ann_map_new['unroll']['factor'] = i_comb[index_unroll] 

            if 'interchange' in ann_map:
                if i_comb[index_interchange] == None:
                    del ann_map_new['interchange']

            if 'stripmine' in ann_map:
                if i_comb[index_stripmine] == None:
                    del ann_map_new['stripmine']
                else:
                    ann_map_new['stripmine']['factor'] = i_comb[index_stripmine] 

            if 'tiling' in ann_map:
                if i_comb[index_tiling] == None:
                    del ann_map_new['tiling']
                else:
                    ann_map_new['tiling']['factor'] = i_comb[index_tiling] 

            # Save it to return
            list_final_maps.append(ann_map_new)

        return list_final_maps  
    
        # Generate one list for each annotation in block/loop from 
        # tuning file and later generate a list of combinations of
        # all annotation.
#        for k, v in ann_map.iteritems():
#            print "%s -> %s" % (k,v)       
#
#            # Check if the value of the key is empty.
#            if v is None:
#                continue
#
#            if 'altdesc' == k:
#                print "Oh yes!!"
#                # gen everything
#                files = glob.glob(v) 
#
#                for f in files:
#                    #v_new = copy.deepcopy(v)
#                    v_new['altdesc'] = f   
#                    dict_tuning_variations.append(v_new)
#            else:
#                dict_tuning_variations.append(v)
#                   
#        dict_tuning_variations = [] 
        #print "----------"
        #print dict_of_tuning_variations  
#        return list_final_maps 
 
