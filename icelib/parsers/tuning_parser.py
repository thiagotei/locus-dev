'''

@author: thiago
'''

import re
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
        self.__measure_original = False
        self.__buildoptions = None
    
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

            if 'measureorig' in self.__tuning_map:
                self.__measure_original = self.__tuning_map['measureorig']
            info("measureorig = %s" % self.__measure_original)

            if 'buildoptions' in self.__tuning_map:
                self.__buildoptions = self.__tuning_map['buildoptions']
            info("buildoptions = %s" % self.__buildoptions)

            if 'baseline' in self.__tuning_map:
                self.__baseline =  self.__tuning_map['baseline']
            info("baseline = %s" % self.__baseline)

    def getBuildOptions(self):
        return self.__buildoptions

    def getBaselineOptions(self):
        return self.__baseline

    # return the flags for a specific compiler
    def getBuildOptionsParams(self, comp):
        return self.__buildoptions[comp] 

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

    def measureOriginal(self):
        return self.__measure_original

    @staticmethod
    def parseIntRangeMinMax(inp):
        #
        # Return min and max of values based on the rule: start..end..jump 
        # 
        ret =  (None,None)
        if isinstance(inp,int): 
             ret = (inp,inp)
        else:
            list_range = string.split(inp, "..")
            if len(list_range) == 2:
                #list_values = range(int(list_range[0]),int(list_range[1])+1)
                ret = (int(list_range[0]),int(list_range[1]))
            elif len(list_range) == 3:
                #list_values = range(int(list_range[0]),int(list_range[1])+1,int(list_range[2]))
                ret = (int(list_range[0]),int(list_range[1]))

        debug("{}".format(ret),name="TuningParser/parseIntRange", level=3)

        return ret 

    @staticmethod
    def parseIntRange(inp):
        if isinstance(inp,int): 
            list_values = [inp]
        else:
            list_range = string.split(inp, "..")
            if len(list_range) == 2:
                list_values = range(int(list_range[0]),int(list_range[1])+1)
            elif len(list_range) == 3:
                list_values = range(int(list_range[0]),int(list_range[1])+1,int(list_range[2]))

        debug("{}".format(list_values),name="TuningParser/parseIntRange", level=3)

        return list_values

    @staticmethod
    def parseInterchangeRange(inp):
        import itertools
        #
        # First split by the ;. Then expand the others 0,*3 or *3 or 0,1,2,*,5
        # The pattern is: [beggning of the sequece],*[length|,end of sequence]
        # Only one '*' is allowed in each seq separated by ;.
        #
        if inp:
            l_orders = string.split(inp, ";")
            l_orders = filter(None, l_orders) 
        else:
            l_orders = [inp]
            
        l_orders_expanded = []

        # Search for a '*'.
        for i_order in l_orders:
            i_order = string.strip(i_order)
            startpos = string.find(i_order,'*')

            if startpos != -1:
                l_suborder = string.split(i_order,",")

                if startpos == 0:
                    # *3 - gen the permutations of the whole sequence.
                    split = string.split(i_order,"*")
                    #FIXME try catch ValueError for int conversion
                    num = int(split[len(split)-1])
                    exp_order = range(0,num+1) 
                    # Calc the permutations    
                    perm = list(itertools.permutations(exp_order))
                    # Tuples of int to str
                    l_perm_order = [','.join([str(ttt) for ttt in j]) for j in perm]

                else:
                    # 0,*3 or 0,1,2,*,5 -  get the beginning of the sequence and last part  
                    suborder_new = ''
                    l_perm_order = ['']

                    for idx, lsub in enumerate(l_suborder):
                        pos = string.find(lsub, "*")

                        if pos != -1:
                            tmp = string.split(lsub,"*")
                            #FIXME try catch ValueError for int conversion
                            if tmp[len(tmp)-1] == '':
                                # Case 0,1,2,*,5
                                exp_order = range(int(l_suborder[idx-1])+1,int(l_suborder[idx+1]))
                            else:
                                # Case 0,*3
                                # FIXME this should be the last lsub!
                                num = int(tmp[len(tmp)-1])
                                exp_order = range(int(l_suborder[idx-1])+1,num+1)

                            # Calc the permutations    
                            perm = list(itertools.permutations(exp_order))
                            # Tuples of int to str
                            perm_str = [','.join([str(ttt) for ttt in j]) for j in perm]
                            # Appending the common beginning 
                            l_perm_order = [y +","+ x for x in perm_str for y in l_perm_order]
                        else:
                            l_perm_order = [x+("" if x == '' else ",")+lsub for x in l_perm_order]

                l_orders_expanded = l_orders_expanded + l_perm_order
            else:
                l_orders_expanded.append(i_order)
                          
                        
        debug("{}".format(l_orders_expanded),name="TuningParser/parseInterchangeRange", level=2)
        return l_orders_expanded

    @staticmethod
    def expandOptimization(opt):
        # It expands the optimization and return if there was an *, + , ?     

        ret = 'none'

        # Each sequence in the map is a dict with only on key, so I
        # can access the [0] pos.
        try:
            i_key = opt.keys()[0]
        except:
            err("Could not acces key ith key in map.", name="TuningParser/genComb")

        # The use of * or + defines if the combinations generated will
        # have the permutations of 0 or more for each transformation or 
        # 1 or more. 1 or more means that each transformations appear at least once
        # in each map. + will generate less combinations thani *.
        # extract * or + in the end of the transformations
        match = re.search('(\w+)\s*(\*|\+|\?)\s*$', i_key)
        if match:
            #
            # Recreate the seq withouth the wildcards *, +, or ?.
            # match.group() is, for instance, stripmine*; 
            # match.group(1) is stripmine;
            # match.group(2) is *;
            # Create one with stripmine and removes the one with stripmine*.
            #
            opt[match.group(1)] = opt[match.group()]
            del(opt[match.group()])

            # Get the new i_key
            try:
                i_key = opt.keys()[0]  
            except:
                err("Could not acces NEW key ith key in map. The match is {}.".format(match.group()), name="TuningParser/genComb")

            if match.group(2) == '*':
                ret = 'star'
                #extra = [None]
                debug("Found a star! {}".format(match.group()), name="TuningParser/genComb", level=3)
            elif match.group(2) == '+':
                ret = 'plus'
                #extra = []
                debug("Found a plus! {}".format(match.group()), name="TuningParser/genComb", level=3)
            elif match.group(2) == '?':
                ret = 'qmark'
                #extra = [None]
                debug("Found a question mark! {}".format(match.group()), name="TuningParser/genComb", level=3)

        return ret
        

    @staticmethod
    def getTuningCombinations(ann_map):

        # The default so far is +. It generates all permutations of 0 or more if none is give. To make the default as *, put extra = [None]
        extra = []

        list_variants = []
        list_final_maps = []
        
        debug("Begin ann_map: {}".format(ann_map), name="TuningParser/genComb", level=2)

        # go over the transformations and generate all variations possible for each case
        for i_ann in ann_map:
        #{
            justFirstVariation = False
        
            res_exp_opt = TuningParser.expandOptimization(i_ann)

            if res_exp_opt == 'star':
                extra = [None]
            elif res_exp_opt == 'plus':
                extra = []
            elif res_exp_opt == 'qmark':
                extra = [None]
                justFirstVariation = True

            debug("Extra is {} .".format(extra), name="TuningParser/genComb", level=3)

            if 'runtime' in i_ann:
                l_rt = extra+['']
                list_variants.append(l_rt)

            elif 'altdesc' in i_ann:
                l_ad = glob.glob(i_ann['altdesc'])
                if justFirstVariation and l_ad:
                    list_variants.append(extra+[l_ad[0]])
                else:
                    list_variants.append(extra+l_ad)

            elif 'unroll' in i_ann:
                #TODO Add the option of a type in the factor (i.e. poweroftwo)
                if 'factor' in i_ann['unroll'] and 'loop' in i_ann['unroll']:  
                    l_unroll = TuningParser.parseIntRange(i_ann['unroll']['factor']) 
                    if justFirstVariation and l_unroll:
                        list_variants.append(extra+[l_unroll[0]])
                    else:
                        list_variants.append(extra+l_unroll)
                else:
                    err("Tuning file wrong format! Unroll should have a factor and loop field.")  

            elif 'interchange' in i_ann:
                if 'order' in i_ann['interchange']:  
                    #list_variants.append(extra+[str(i_ann['interchange']['order'])])
                    l_interchange = TuningParser.parseInterchangeRange(i_ann['interchange']['order'])
                    if justFirstVariation and l_interchange:
                        list_variants.append(extra+[l_interchange[0]])
                    else:
                        list_variants.append(extra+l_interchange)
                else:
                    err("Tuning file wrong format! Interchange should have a order field.") 

            elif 'stripmine' in i_ann:
                #TODO Add the option of a type in the factor (i.e. poweroftwo)
                if 'factor' in i_ann['stripmine'] and 'loop' in i_ann['stripmine']:  
                    l_stripmine = TuningParser.parseIntRange(i_ann['stripmine']['factor']) 
                    if justFirstVariation and l_stripmine:
                        list_variants.append(extra+[l_stripmine[0]])
                    else:
                        list_variants.append(extra+l_stripmine)
                else:
                    err("Tuning file wrong format! StripMine should have a factor and loop field.")   

            #TODO simplifying by getting the key
            elif 'tiling' in i_ann:
                if 'factor' in i_ann['tiling'] and 'loop' in i_ann['tiling']:  
                    l_tiling = TuningParser.parseIntRange(i_ann['tiling']['factor']) 
                    if justFirstVariation and l_tiling:
                        list_variants.append(extra+[l_tiling[0]])
                    else:
                        list_variants.append(extra+l_tiling )
                else:
                    err("Tuning file wrong format! Tiling should have a factor and loop field.")          

        #}

        debug('variants: %s'% (list_variants), name='TuningParser/genComb',level=3)

        # 
        # Assuming that only on original (or empty) combination
        # has been generated.
        #
        alreadyFoundOriginal = False

        # Gen all the combinations for the current ann_map
        combs = Combs.genCombinations(list_variants)
        debug('combs: %s'% (combs),name='TuningParser/genComb',level=3)

        # Go over the combinations and generate new mappings
        for i_comb in combs:
            ann_map_new = []
            for c, a in zip(i_comb,ann_map):
                if c != None:  
                    a_new = copy.deepcopy(a)
                    # TODO simplifying this by getting the key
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
                    else:
                        err("Did not find the expected transformations.", name='TuningParser/genComb')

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
                debug("Found the original - {} - and removed it.".format(ann_map_new), name="TuningParser/genComb", level=3)
                alreadyFoundOriginal = True

        debug("End ann_map: {}".format(list_final_maps), name="TuningParser/genComb", level=2)
        return list_final_maps

