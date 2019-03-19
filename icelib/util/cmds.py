'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import subprocess, logging, sys

log = logging.getLogger("Commands")

class Commands:

    def __init__(self):
        pass

    @staticmethod
    def callCmd(cmd):
        try:
            log.debug("invoked: {}".format(cmd))

            #rename the original file to use the name for the generated ones.
            p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
            output, error_out  = p.communicate()

#            log.debug(output)
#            log.debug(error_out)

#            if p.returncode:
#                raise RuntimeError(output,error_out)

        except Exception as e:
            #log.error("{}".format(e))
            raise

        return (output,error_out, p.returncode)

    @staticmethod
    def callCmdDic(cmd):
        stdout, stderr, retcode = Commands.callCmd(cmd)
        return {'stdout': stdout,
                'stderr': stderr,
                'retcode': retcode}

