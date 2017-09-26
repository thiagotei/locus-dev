
from search import SearchTool

import sys
import adddeps

import opentuner
#print('\n'.join(sys.path))
#print sys.path
from opentuner.search.manipulator import ConfigurationManipulator
from opentuner import IntegerParameter
from opentuner.measurement import MeasurementInterface
from opentuner import Result

class OpenTunerTool(SearchTool, MeasurementInterface):
#class OpenTunerTool(MeasurementInterface):
#class OpenTunerTool(SearchTool):
    """ """
    
    def __init__(self, args, opt_space):
        MeasurementInterface.__init__(self, args)
        SearchTool.__init__(self, "OpenTuner")
        self.__args = args
        self.__opt_space = opt_space
        print opt_space

    def manipulator(self):
       #TODO go through the opt_space and convert it to space of opentuner 
       print "[OpenTunerTool] manipulator. "
       manipulator = ConfigurationManipulator()
       manipulator.add_parameter(
               IntegerParameter('matSize', 1, 10))
       return manipulator

    def run(self, desired_result, input, limit):
        print "[OpenTunerTool] run. "
        cfg = desired_result.configuration.data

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
       self.manipulator().save_to_file(configuration.data, 'ice_test_final_config.json')

    def main(self):
        from opentuner.tuningrunmain import TuningRunMain
        return TuningRunMain(self, self.__args).main()


