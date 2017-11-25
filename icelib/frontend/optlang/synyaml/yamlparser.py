'''

@author: thiago
'''

import yaml
from icelib.optspace.optspace import OptSpace, OptUniverse

#  _                                    _
# |  matmul:                             | 
# |      <cond:>          ] OptNodeCond  |
# |			tool.opt:     -              | OptSpace
# |				paramA:    | OptNode     | 
# |				paramB:    |             |
# |                       _|             |
#  -                                    -
# This parser require each optspace gotta have at least one cond.

class YamlParser:
    """ Parser the optimization file in yaml format to optspace  """

    
    def __init__(self, optmization_file_name):
        #debug(" Init - {}".format(optmization_file_name), name="TuningParser", level=1)

        self.__keywords_map = None
        self.__optmization_map  = None

        print "&&& YamlParser "
        if optmization_file_name:
            try:
                optmization_file = open(optmization_file_name)
         #       info("Using optmization file: %s " % optmization_file_name) 
                self.__optmization_map = yaml.safe_load(optmization_file)

            except Exception, e:
                print  "Error reading yaml ",str(e)
                #exit(str(e),1,True)
        
        if self.__optmization_map:
            if 'compilers' in self.__optmization_map:
				self.__keywords_map.update(self.__optmization_map['compilers']) 
#                self.__compilers = self.__optmization_map['compilers']
          #  info("compilers = %s" % self.__keywords_map['compilers'])

            if 'prebuildcmd' in self.__optmization_map:
				self.__keywords_map.update(self.__optmization_map['prebuildcmd']) 
                #self.__prebuildcmd = self.__optmization_map['prebuildcmd']
           # info("prebuildcmd = %s" % self.__keywords_map['prebuildcmd'])

            if 'buildcmd' in self.__optmization_map:
				self.__keywords_map.update(self.__optmization_map['buildcmd']) 
                #self.__buildcmd = self.__optmization_map['buildcmd']
          #  info("buildcmd = %s" % self.__keywords_map['buildcmd']) 

            if 'runcmd' in self.__optmization_map:
				self.__keywords_map.update(self.__optmization_map['runcmd']) 
                #self.__runcmd = self.__optmization_map['runcmd']
          #  info("runcmd = %s" % self.__keywords_map['runcmd']) 

            if 'tuning' in self.__optmization_map:
				self.__keywords_map.update(self.__optmization_map['tuning']) 
                #self.__tuning = self.__optmization_map['tuning']
          #  info("tuning = %s" % self.__keywords_map['tuning']) 

    def parse(self):
        """ Parse the optimization file and create the optspace data """
        if not self.__optmization_map:
            raise RuntimeError("No map on the Yaml")

        optuni = OptUniverse(self.__keywords_map)
        for kseq, vseq in self.__optmization_map.iteritems():
            print "&&& Yaml parses"
#            if kseq in self.__keywords_map:
#                continue

#            depth = 0

#            if vseq is not None:
                # Level 0 (seq)
#                optsp = OptSpace(kseq)
#
                # Go through list of conditionals for the current sequence in the tuning map (variable vseq).
#                for cond in vseq:
                    # Level 1 (cond)
#                    depth = depth + 1

                    # Each element of the list of conditionals is dictionary that should have 
                    # only one element.
#                    kcond, vcond = cond.items()[0]
#                    optcond = OptNodeCond(kcond)
#                    optsp.addOptNode(optcond)

#                    for opt in vcond:
#                        nd = OptNode(opt)
#                        optsp.addOptNode(nd)
                    # endfor vcond
                # endfor vseq 					
            #endif
        #endfor    
        return optuni 
		
	
