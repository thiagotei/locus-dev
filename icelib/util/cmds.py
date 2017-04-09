'''

@author: thiago
'''

import subprocess
from icelib.util.globals import *

class Commands:

    def __init__(self):
        pass

    @staticmethod
    def callCmd(cmd):
        try:
            debug("invoked: {} .".format(cmd),  name="Commands/callCmd", level=3)
            
            #rename the original file to use the name for the generated ones.
            p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
            output, error_out  = p.communicate()

            debug(output)
            debug(error_out)
            
            if p.returncode:
                raise Exception(error_out)
            
        except Exception as e:
            exit(str(e),1, True)
            
        return (output,error_out)
