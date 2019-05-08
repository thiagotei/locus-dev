'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

#import subprocess
import subprocess32 as subprocess
import logging, sys, time

log = logging.getLogger("Commands")

class Commands:

    def __init__(self):
        pass

    @staticmethod
    def callCmd(cmd, timeout=None):
        output = None
        error_out = None
        retcode = None
        try:
            log.debug("invoked: {} timeout: {}".format(cmd, timeout))

            #rename the original file to use the name for the generated ones.
            #p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
            #output, error_out  = p.communicate()

            t0 = time.time()
            cplproc = subprocess.run(cmd, shell=True, stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=timeout)
            t1 = time.time()
            output = cplproc.stdout
            error_out = cplproc.stderr
            retcode = cplproc.returncode

        except subprocess.TimeoutExpired as e:
            #t1 = time.time()
            elapsed = e.timeout
            log.warn("Process ran for too long. {}".format(e.timeout))

        except Exception as e:
            #log.error("{}".format(e))
            raise
        else:
            elapsed = t1 - t0
        #endtry

        return (output, error_out, retcode, elapsed)

    @staticmethod
    def callCmdDic(cmd, timeout=None):
        stdout, stderr, retcode, elapsed = Commands.callCmd(cmd, timeout)
        return {'stdout': stdout,
                'stderr': stderr,
                'retcode': retcode,
                'elapsed': elapsed}

