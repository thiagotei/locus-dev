
from search import SearchTool

import sys
import adddeps

from icelib.util.readinput import ReadInput
from icelib.transfs.genCode import GenCode
from icelib.parsers.tuning_parser import TuningParser
from icelib.util.globals import *
from icelib.util.misc import *

import opentuner
from opentuner.search.manipulator import ConfigurationManipulator,BooleanParameter,PowerOfTwoParameter
from opentuner import IntegerParameter, PermutationParameter
from opentuner.measurement import MeasurementInterface
from opentuner import Result

class OpenTunerTool(SearchTool, MeasurementInterface):
#class OpenTunerTool(MeasurementInterface):
#class OpenTunerTool(SearchTool):
    """ """
    
    def __init__(self, args, opt_space, codefiles, outputmode, runcmd=None, buildcmd=None, compiler=None, buildoptionsparams=None, externalTimingModulePath=None, externalTimingFunc=None):
        print "&[OpenTunerTool] constructor"
        MeasurementInterface.__init__(self, args)
        print "&[OpenTunerTool] const end"
        SearchTool.__init__(self, "OpenTuner")
        self.__args = args
        self.__opt_space = opt_space
        self.__codefiles = codefiles
        self.__outputmode = outputmode
        self.__runcmd = runcmd
        self.__buildcmd = buildcmd
        self.__manipulator = None
        self.__externalTimingModulePath = externalTimingModulePath
        self.__externalTimingFunc = externalTimingFunc
        self.__compiler = compiler # which compiler to be used at the search
        self.__buildoptionsparams = buildoptionsparams # only defines options for a compiler
        self.convertOptSpace(self.__opt_space)
        #TODO get outputmode, runcmd, buildcmd
#        print opt_space

    def convertOptSpace(self, opt_space):
        #go through the opt_space and convert it to space of opentuner 
        self.__manipulator = ConfigurationManipulator()
        for key,opts in opt_space.iteritems(): 
            print "[convertOptSpace] key: ", key
            ind_opt = 0 # This is to keep the original order of opts as in the optimization file.
            #expand the optimizations
            for opt in opts:
                print "[convertOptSpace] opt: ", opt
                #Get if the optimizations has a *, + , or ?
                res_exp_opt = TuningParser.expandOptimization(opt)
                print opt
                try:
                    i_opt = opt.keys()[0]
                except:
                    err("Could not acces key ith key in map.", name="Opentunertool/convertOptSpace")

                # TODO semantics of *,+,?
                # The opt tool should define which type of parameters (i.r InteegerParam, EnumParameter, BooleanParam).
                # In cases, it should also define which values means that the optimization is not applied. For instance,
                # in the stripmine if it the factori, which is a IntergerParam, 
                # is set to 0 (or 1) it means that no optimization is performed. For cases such as BoleanParam and EnumParam it
                # is easier.
                # 
                # TODO call the optimization tool interface to express how space is for this tool.
                if i_opt == 'unroll' or i_opt == 'stripmine':
                    (_min, _max) = TuningParser.parseIntRangeMinMax(opt[i_opt]['factor'])
                    debug("min: {} max: {} opt: {}".format(_min,_max,i_opt),name="Opentunertool/convertOptSpace", level=2)
                    tgt_loop = opt[i_opt]['loop']
                    if 'type' in opt[i_opt] and opt[i_opt]['type'] == 'poweroftwo':
                        self.__manipulator.add_parameter(
                            PowerOfTwoParameter(('opttool',key, ind_opt, i_opt, tgt_loop), _min, _max))
                    else:
                        self.__manipulator.add_parameter(
                            IntegerParameter(('opttool',key, ind_opt, i_opt, tgt_loop), _min, _max))

                    ind_opt += 1
                elif i_opt == 'interchange':
                    # Transform string in a list
                    #seq = opt[i_opt]['order'].split(",") 
                    #debug("{}".format(seq),name="Opentunertool/parseRangeMinMax", level=2)
                    # Get the string from order field and split by a , generating a list.

                    self.__manipulator.add_parameter(BooleanParameter(('opttool',key, ind_opt, i_opt, opt[i_opt]['order'])))

                    #TODO usually the interchange needs some limitations on all permutations (i.e. matrix multiplication)
                    # but I still dont know how to apply it using the opentuner.
                    #self.__manipulator.add_parameter(PermutationParameter((key, ind_opt, i_opt), seq))
                    ind_opt += 1
                else:
                    warn("not found the right way to convert space!", name="Opentunertool/convertOptSpace")

                #self.__manipulator.add_parameter(
                #       IntegerParameter('matSize', 1, 10))
        
        if self.__buildoptionsparams and 'params' in self.__buildoptionsparams:
            params_dict = self.__buildoptionsparams['params']
            # Iterate over the params
            for key, val in params_dict.iteritems(): 
                #self.__manipulator.add_parameter(IntegerParameter('COPTV',0,3))
                self.__manipulator.add_parameter(IntegerParameter(key,val['min'],val['max']))

        info("[OpenTunerTool] Search space size: {}".format(self.__manipulator.search_space_size()))

    @staticmethod 
    def convertDesiredResult(cfg):
        # Convert cfg of this form
        # {('matmul', 'stripmine', 3): 8, ('matmul', 'interchange'): ['0', '4', '1', '5', '3', '2'], ('matmul', 'stripmine', 4): 8} 
        # that comes from a cfg to
        # {'matmul': [{'stripmine': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}], 'matmulRepeat': [{'unroll': {'loop': 4, 'factor': 5}}, {'stripmine': {'loop': 3, 'factor': 3}}]}
        #
        cfg_map = {}
        add_cur_opt = True # Used when optimizations are carried out.
        for key, val in cfg.iteritems(): 
            _type = key[0]

            # Only opttool optimizations should be put on the dict.
            if _type != 'opttool':
                continue 

            annot = key[1]
            pos = key[2]
            opt =  key[3]
            if annot not in cfg_map:
                cfg_map[annot] = []

            opt_dict = {}
            opt_dict[opt] = {}
            if opt == 'unroll' or opt == 'stripmine':
                tgt_loop = key[4]
                opt_dict[opt]['loop'] = tgt_loop  
                opt_dict[opt]['factor'] = val
            elif opt == 'interchange':
                # This if the interchange is BooleanParameter
                if val:
                    tgt_order = key[4] 
                    opt_dict[opt]['order'] = tgt_order
                else:
                    add_cur_opt = False
                
                # This if the interchange is PermutationParameter
                #tgt_order = ','.join(val)
                #opt_dict[opt]['order'] = tgt_order 
            else:
                add_cur_opt = False
                warn("not found the right way to convert space!", name="Opentunertool/convertDesiredResult")

            if add_cur_opt:
                cfg_map[annot].append((pos, opt_dict))

            add_cur_opt = True

        # Sort the optimization according to the file.
        # Order matters.
        for key in cfg_map.iterkeys():
            cfg_map[key].sort()
            cfg_map[key] = [x for _,x in cfg_map[key]]
        
        return cfg_map
    

    def manipulator(self):
        print "&[OpenTunerTool] manipulator. "
        return self.getManipulator() 

    #def run(self, desired_result, input, limit):
    def compile_and_run(self, desired_result, input, limit):
        print "[OpenTunerTool] run. "
        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        #print "input ", input
        debug("cfg_id: {}\n{}".format(cfg_id, cfg), name="Opentunertool/compile_and_run", level=2)
        cfg_map = OpenTunerTool.convertDesiredResult(cfg)

        debug("cfg_map:\n{}".format(cfg_map), name="Opentunertool/compile_and_run", level=3)

        undoList = []

        # Go through the files specified
        for srcfile, typefile in self.__codefiles:

            code_seq = ReadInput.parseSourceFile(srcfile, typefile)
            
            res = GenCode.genCode(cfg_map, code_seq, srcfile, typefile, self.__outputmode, cfg_id)

            if res is not None:
                undoList.append(res)

        params_buildcmd = ""
        tmpbuildcmd = self.__buildcmd
        if self.__buildcmd and self.__outputmode != ICE_OUTPUT_MODE_STDOUT:
            #tmpbuildcmd = self.__buildcmd.format(COPTV="-O"+str(cfg['COPTV']))
            if self.__buildoptionsparams and 'params' in self.__buildoptionsparams:
                params_dict = self.__buildoptionsparams['params']
                # Iterate over the params
                for key in params_dict: 
                    # Check if the param is also part of the cfg.
                    if key in cfg: 
                        params_buildcmd += " "+key+str(cfg[key])
                         
            if self.__compiler and self.__buildoptionsparams:
                tmpbuildcmd = tmpbuildcmd.format(compiler=self.__compiler,params="\""+params_buildcmd+"\"")
            elif self.__compiler:
                tmpbuildcmd = tmpbuildcmd.format(compiler=self.__compiler)
            elif self.buildoptionsparams:
                tmpbuildcmd = tmpbuildcmd.format(params=params_buildcmd)

            debug("buildcmd: {}".format(tmpbuildcmd), name="OpenTunerTool/compile_and_run", level=2)
            build_result = self.call_program(tmpbuildcmd)
            assert build_result['returncode'] == 0 

        if self.__runcmd and self.__outputmode != ICE_OUTPUT_MODE_STDOUT:
            run_result = self.call_program(self.__runcmd)
            assert run_result['returncode'] == 0
        else:
            warn("no run cmd!", name="Opentunertool/convertOptSpace")

        if self.__outputmode == ICE_OUTPUT_MODE_INPLACE:
            for ud in undoList:
                debug("undoList after each run: %s" % undoList, name="OpenTunerTool/compile_and_run", level=3)
                unwindRename(ud[1], ud[0]) 

        # Load the function to parse metric (timing) results accordingly to the user's output.
        # Examples are shown in the end of this file.
        if module_exists(self.__externalTimingModulePath) and \
                function_exists(self.__externalTimingModulePath, self.__externalTimingFunc):
            import imp
            timing_module = imp.load_source("",self.__externalTimingModulePath)
            timing_func = getattr(timing_module, self.__externalTimingFunc)
            #metric = timing_func(std, error)   
            metric = timing_func(run_result['stdout'], run_result['stderr'])   
            debug("Using external function to get kernel timing: {}".format(self.__externalTimingFunc), name="OpenTunerTool/compile_and_run", level=3)
        else:
            metric = run_result['time']

        info("[OpenTunerTool] Run cfg_id: {} time: {} cc: {} cfg: {}".format(cfg_id, metric, self.__compiler, cfg))
        return Result(time=metric)


    def save_final_config(self, configuration):
      # print "[OpenTunerTool] save_final_config. "
       #self.manipulator().save_to_file(configuration.data, 'ice_test_final_config.json')
       #print configuration.data
       info("[OpenTunerTool] Final config: {}".format(configuration.data))
       #self.getManipulator().save_to_file(configuration.data, 'ice_test_final_config.json')
       #print "&[OpenTunerTool] save_final_config end."

    def main(self):
        from opentuner.tuningrunmain import TuningRunMain
        print "&[OpenTunerTool] main begin"
        oj = TuningRunMain(self, self.__args)
        print "&[OpenTunerTool] oj end"
        oh = oj.main() 
#        print " conf_id: ",oj.search_driver.best_result.configuration_id, " \nconf: ", 
#        bres = oj.search_driver.best_result
#        info("[OpenTunerTool] Best cfg id: {} time: {}\n{}".format(bres.configuration_id, bres.time, bres.configuration))
        print "&[OpenTunerTool] main end"
        return oj
        #return TuningRunMain(self, self.__args).main()

    def getManipulator(self):
        return self.__manipulator

