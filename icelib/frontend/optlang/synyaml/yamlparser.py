'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import yaml, argparse, string, logging
import sys, copy
from icelib.optspace.optspaceinterface import OptSpace, OptUniverse,\
OptNodeCond, OptNode, Search, OptTool
from icelib.frontend.optlang.optinterface import AbstractOptFrontend
from icelib.util.misc import getDynClass, getOptClass, getToolClass

#  _                                    _
# |  matmul:                             | 
# |      <cond:>          ] OptNodeCond  |
# |			tool.opt:     -              | OptSpace
# |				paramA:    | OptNode     | 
# |				paramB:    |             |
# |                       _|             |
#  -                                    -
# This parser require each optspace gotta have at least one cond.

argparser = argparse.ArgumentParser(add_help=False)
argparser.add_argument('--tuningfile','-t', type=str,
                        required=True,
                       help="Specifies the tuning file.")

log = logging.getLogger("YamlParser")

class YamlParser(AbstractOptFrontend):
    """ Parser the optimization file in yaml format to optspace  """

    _keywords = ['compilers', 'prebuildcmd', 'buildcmd', 'runcmd', 'tuning', 'search']

    def __init__(self, optmization_file_name):
        #debug(" Init - {}".format(optmization_file_name), name="TuningParser", level=1)
        
        
        self.__keywords_map = {}
        self.__optmization_map  = None

#        print "^^&&& YamlParser "
        if optmization_file_name:
            try:
                optmization_file = open(optmization_file_name)
         #       info("Using optmization file: %s " % optmization_file_name) 
                self.__optmization_map = yaml.safe_load(optmization_file)

            except Exception, e:
                log.error("Error reading yaml {}".format(e))
                sys.exit()
                #exit(str(e),1,True)
         
        if self.__optmization_map:
            for k in YamlParser._keywords:
                if k in self.__optmization_map:
                    self.__keywords_map[k] = self.__optmization_map[k]
                    del self.__optmization_map[k]

    def genOptUni(self):
        """ Parse the optimization file and create the optspace data """
        if not self.__optmization_map:
            raise RuntimeError("No map on the Yaml")

        if 'search' in self.__keywords_map: 
            # put search in a object
            se = Search(**self.__keywords_map['search'])
            del self.__keywords_map['search'] # it should not be considered as keyword. Keyword are global variables


#        print self.__optmization_map
        optuni = OptUniverse(self.__keywords_map, se)
        for kseq, vseq in self.__optmization_map.iteritems():
#            if kseq in self.__keywords_map:
#                continue

            depth = 0

            if vseq is not None:
#                print 'vseq ', vseq
                # Level 0 (seq)
                optsp = OptSpace(kseq)
                optuni.addOptSpace(kseq, optsp)

                for opt in vseq:
#                    print 'opt ', opt
                    currkey = opt.keys()[0]
                    tmpdict = copy.deepcopy(opt[currkey])
                    # Loading the tool module (eg. RoseUiuc, Pips)$
                    try:
                        classname = str(currkey).split('.')[0]
                        toolclass = getToolClass('icelib.tools.opts.', classname)
                        # Loading the nested class that represents the optimization.
                        optclass = getOptClass(toolclass, str(currkey).split('.')[1])
                    except Exception, e:
                        log.error("%s", e)
                        sys.exit(1)

                    paramtypes = optclass.getParams()
                    paramsearchtypes = optclass.getSearchParams()

                    # Go through optimizations parameters.
                    for p, v in tmpdict.iteritems():
                        if p in paramtypes:
                            if type(v) <> paramtypes[p]:
                                log.error("In {} optimization: {} value of" 
                                        " param: {}, {} is incorrect. Should "
                                        "be {} instead of {}.".format(kseq,currkey, p,v,
                                    paramtypes[p], type(v)))
                                sys.exit(1)

                        elif p in paramsearchtypes:
                            if type(v) not in paramsearchtypes[p]:
                                log.error("In {} optimization: {} value of "
                                "param: {}, {} is incorrect. Should be {} "
                                "instead of {}.".format(kseq,currkey, p,v,
                                    paramtypes[p], type(v)))
                                sys.exit(1)

                            # This should be added underneath to factor.
                            # I can have 3 types of optimizations' params: 
                            # have range, fixed , 
                            if isinstance(v, str) and v.find("..") > 0:
                                # append to the dict and remove the previous
                                updict = YamlParser.parseIntRangeMinMax(v)
                                opt[currkey][p] = updict
                            elif isinstance(v, int):
                                updict = {'min' : v, 'max': v, 'step': 1}
                                opt[currkey][p] = updict
                            #endif
                        #endif
                    #endfor tmpdict
                    log.debug("After {}".format(opt[currkey]))
                    nd = OptNode(OptTool(currkey,opt[currkey]))
                    optsp.addOptNode(nd)

                # endfor vseq
            #endif
        #endfor
        return optuni 

    @staticmethod
    def parseIntRangeMinMax(inp):
        """ Parse parameters that contain start..end..step into three\
        different keys.\
        """
        ret = {'min' : 0, 'max': 0, 'step': 1}
        if isinstance(inp,int): 
            ret = {'min' : inp, 'max': inp, 'step': 1}
        else:
            list_range = string.split(inp, "..")
            if len(list_range) == 2:
                #list_values = range(int(list_range[0]),int(list_range[1])+1)
                ret = {'min' : int(list_range[0]), 'max': int(list_range[1]), 'step': 1}
            elif len(list_range) == 3:
                ret = {'min' : int(list_range[0]), 'max': int(list_range[1]), 'step': int(list_range[2])}

        log.debug("{}".format(ret))

        return ret 
        

    def parseWithCond(self):
        """ Parse the optimization file and create the optspace data """
        if not self.__optmization_map:
            raise RuntimeError("No map on the Yaml")

        print self.__optmization_map
        optuni = OptUniverse(self.__keywords_map)
        for kseq, vseq in self.__optmization_map.iteritems():
            print "&&& Yaml parses"
            if kseq in self.__keywords_map:
                continue

            depth = 0

            if vseq is not None:
                print 'vseq ', vseq
                # Level 0 (seq)
                optsp = OptSpace(kseq)

                # Go through list of conditionals for the current sequence in the tuning map (variable vseq).
                for cond in vseq:
                    # Level 1 (cond)
                    depth = depth + 1

                    # Each element of the list of conditionals is dictionary that should have 
                    # only one element.
                    print 'cond ',cond
                    #kcond, vcond = cond.items()[0]
                    optcond = OptNodeCond(cond)
                    optsp.addOptNode(optcond)
                    vcond = vseq[cond]
                
                    for opt in vcond:
#                        print opt
                        currkey = opt.keys()[0]
                        nd = OptNode(OptTool(currkey,opt[currkey]))
                        optsp.addOptNode(nd)
                   # endfor vcond
                # endfor vseq
            #endif
        #endfor
        return optuni 
