'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys
import argparse, copy
import adddeps
from hyperopt import hp

argparser = argparse.ArgumentParser(add_help=False)

logice = logging.getLogger("HyperOptTool")

class HyperOptTool(AbstractSearchTool, MeasurementInterface):
    """ HyperOpt driver to search optimization space """

    def __init__(self, iceargs):
        self.iceargs = iceargs
        self.optuni = None

        logice.debug("HyperOptTool init")

    def convertOptUni(self, optuni):
        logice.debug("start")
        self.optuni = optuni
        #
        # Describe the optimization space
        # Example: 
        # hyopspace = { 
        #  'matmul_pips_tiling_0': hp.choice('choice',[
        #                       [], # Represents not using
        #                       { 'factor1': hp.quniform('factor1_int', v1.min,
        #                       v1.max, 1),
        #                         'factor2': hp.quniform('factor2_int', v2.min,
        #                       v2.max, 1)}
        #}
        hyopspace = {}

        #
        # Going through the optimization space in optimization universe.
        #
        for space in self.optuni:
            ind_opt = 0
            for opt in space.traverse():
                logice.debug("opt %s",opt.val.name)

                # Getting the parameters about the search and the optimization
                # to give to OpenTuner.
                optclass = opt.val.classptr # get the optimization class
                optname = optclass.getOptName()
                searchparamsspec = optclass.getSearchParams() # Types of parameters required by the tool
                searchparamstype = optclass.getSearchTypes() # Types for the search
                toolname = optclass.getToolName()

                hyopname = "{}_{}_{}_{}".format(space.name, toolname, optname,
                        ind_opt)

                # TODO check if it is case of not having this optmizations
                # (check * and +)
                # None here means it put on the space of optimization the non
                # use of this optimization.
                hyopparams = {}
                hyopspace[hyopname] = hp.choice('{}_choice'.format(hyopname),
                        [None,hyopparams])

                # Going through the search params of current optimization
                for p, v in opt.val.params.iteritems():
                    logice.debug("sp {} = {} type {}".format(p,v,type(v)))
                    # Check if there is any search params
                    #TODO check if the attribute is a star, which means that the instruction 
                    # So far star is not used with opentuner
#                    if not searchparamsspec:
#                        self.__manipulator
#                    else:
                    paramname = "{}_{}".format(hyopname,p)
                    if p in searchparamsspec:
                        obj = ToolSpec(space.name, toolname, optname, ind_opt,\
                                p, None, ToolSpec.OPTTOOL)
                        objrepr = repr(obj)
                        self.otparamdict[objrepr] = obj

                        if type(v) == PowerOfTwo:
                            hyopparams[paramname] = h.quniform("{}_int".format(paramname), v.min, v.max, 1)

                        elif type(v) == Integer:
                            hyopparams[paramname] = h.quniform("{}_int".format(paramname), v.min, v.max, 1)

                        elif type(v) == Boolean:
                            hyopparams[paramname] = h.choice("{}_bool".format(paramname), [True, False])

                        elif type(v) == Enum:
                            hyopparams[paramname] = h.choice("{}_enum".format(paramname), v.options)

                        elif type(v) == str or type(v) == int:
                            # Here the searchable parameter have only option,
                            # which means they dont need to be searchable.
                            # add them to the paramtup so they will be using
                            # when optimizing tool is called.
                            logice.warn("searchable param - {} = {} - do not require "
                                    "search. ".format(p,v))
                        else:
                            logice.error("Could not find the correct type for the "
                                "param - {} - in opt {} in "
                                "{}!".format(opt.val.name, space.name))
                        #endif
                    #endif searchparamsspec
                    #endif
                #endfor

                ind_opt = ind_opt + 1
            #endfor opt
        #endfor space

        # FIXME Put availability to other types of params such as enum and check
        # if name of params do not coiincide with names on the code regions.
        if self.optuni.search.buildoptions and 'params' in self.optuni.search.buildoptions:
            params_dict = self.optuni.search.buildoptions['params']
            # Iterate over the params
            for key, val in params_dict.iteritems(): 
                if key in hyopspace:
                    #TODO raise and exception instead
                    log.error("Code region has the name of a param!")
                    sys.exit(1)

                hyopspace[key] = h.quniform(key+"_int",val['min'],val['max'],1)

        # Check if there is anything to search!
        if not hyopspace:
            return False
        else:
            logice.info("Search space size: {} keys".format(len(hyopspace))))
            return True


    def search(self, parsedsrcfiles):
        pass
