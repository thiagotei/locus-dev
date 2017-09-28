
from search import SearchTool

import sys
import adddeps

from icelib.parsers.tuning_parser import TuningParser
from icelib.util.globals import *

import opentuner
from opentuner.search.manipulator import ConfigurationManipulator
from opentuner import IntegerParameter, PermutationParameter
from opentuner.measurement import MeasurementInterface
from opentuner import Result

class OpenTunerTool(SearchTool, MeasurementInterface):
#class OpenTunerTool(MeasurementInterface):
#class OpenTunerTool(SearchTool):
    """ """
    
    def __init__(self, args, opt_space):
        print "&[OpenTunerTool] constructor"
        MeasurementInterface.__init__(self, args)
        print "&[OpenTunerTool] const end"
        SearchTool.__init__(self, "OpenTuner")
        self.__args = args
        self.__opt_space = opt_space
        self.__manipulator = None
        self.convertOptSpace(self.__opt_space)
#        print opt_space

    def convertOptSpace(self, opt_space):
        #go through the opt_space and convert it to space of opentuner 
        self.__manipulator = ConfigurationManipulator()
        for key,opts in opt_space.iteritems(): 
            print "[convertOptSpace] key: ", key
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
                # TODO call the optimization tool interface to express how space is for this tool.
                if i_opt == 'unroll' or i_opt == 'stripmine':
                    (_min, _max) = TuningParser.parseIntRangeMinMax(opt[i_opt]['factor'])
                    debug("min: {} max: {} opt: {}".format(_min,_max,i_opt),name="Opentunertool/convertOptSpace", level=2)
                    tgt_loop = opt[i_opt]['loop']
                    self.__manipulator.add_parameter(
                            IntegerParameter((key, i_opt, tgt_loop), _min, _max))
                elif i_opt == 'interchange':
                    # Get the string from order field and split by a , generating a list.
                    seq = opt[i_opt]['order'].split(",") 
                    debug("{}".format(seq),name="Opentunertool/parseRangeMinMax", level=2)
                    self.__manipulator.add_parameter(PermutationParameter((key, i_opt), seq))
                else:
                    warn("not found the right way to convert space!", name="Opentunertool/convertOptSpace")

                #self.__manipulator.add_parameter(
                #       IntegerParameter('matSize', 1, 10))

    def manipulator(self):
        print "&[OpenTunerTool] manipulator. "
        return self.getManipulator() 

    def run(self, desired_result, input, limit):
        print "[OpenTunerTool] run. "
        cfg = desired_result.configuration.data

        print cfg
#        gcc_cmd = 'gcc mmc.c '
#        gcc_cmd += '-D{0}={1}'.format('matSize', cfg['matSize'])
#        gcc_cmd += ' -o ./tmp.bin'

        gcc_cmd = 'make clean mmc'
        compile_result = self.call_program(gcc_cmd)
        assert compile_result['returncode'] == 0
        
        run_cmd = './mmc'

        run_result = self.call_program(run_cmd)
        assert run_result['returncode'] == 0
        return Result(time=run_result['time'])


    def save_final_config(self, configuration):
       print "[OpenTunerTool] save_final_config. "
       #self.manipulator().save_to_file(configuration.data, 'ice_test_final_config.json')
       print configuration.data
       #self.getManipulator().save_to_file(configuration.data, 'ice_test_final_config.json')
       print "&[OpenTunerTool] save_final_config end."

    def main(self):
        from opentuner.tuningrunmain import TuningRunMain
        print "&[OpenTunerTool] main begin"
        oj = TuningRunMain(self, self.__args)
        print "&[OpenTunerTool] oj end"
        oh = oj.main() 
        print "&[OpenTunerTool] main end"
        return oh
        #return TuningRunMain(self, self.__args).main()

    def getManipulator(self):
        return self.__manipulator

