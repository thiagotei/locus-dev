'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from icelib.util.cmds import Commands

log = logging.getLogger(__name__) 

class DefaultHandler():

    def __init__(self):
        pass

    @classmethod
    def run(cls, cmd, timeout=None, limstd=600, limerr=600):
        log.info("Running... {}". format(runcmd))

        retdic = Commands.callCmdDic(cmd, timeout)
        retcode = retdic['returncode']
        stdout = retdic['stdout']
        stderr = retdic['stderr']
        elapsed = retdic['time']

        log.info("Running outcome elapsed: {} retcode: {}\n\tstdout:\n{}\n\tstderr:\n{}".format(
                elapsed, retcode, stdout[-limstd:], stderr[-limerr:]))

        return retdic
    #endif

class DefaultHandlerRaise():

    def __init__(self):
        pass

    @classmethod
    def run(cls, cmd, timeout=None, limstd=600, limerr=600):
        log.info("Running... {}". format(runcmd))

        retdic = Commands.callCmdDic(cmd, timeout)
        retcode = retdic['returncode']
        stdout = retdic['stdout']
        stderr = retdic['stderr']
        elapsed = retdic['time']

        if retcode is not None and retcode:
            log.error("retcode: {}\nstdout:\n{}\nstderr:\n{}".format(
                retcode, stdout[-limstd:], stderr[-limerr:]))
            raise RuntimeError("Problem running cmd!")

        else:
            log.info("Running outcome elapsed: {} retcode: {}\n\tstdout:\n{}\n\tstderr:\n{}".format(
                elapsed, retcode, stdout[-limstd:], stderr[-limerr:]))

        return retdic
    #endif

class PrebuildHandler(DefaultHandlerRaise):
    pass

class BuildHandler(DefaultHandlerRaise):
    pass

class EvalHandler(DefaultHandlerRaise):
    pass

class CheckHandler(DefaultHandler):
    pass

class ResultHandler():

    def __init__(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self):
        pass

    def run(self, cfgid, cfgsexecuted, cfg, 
            bldres, evalres, chkres, searchnodes, 
            metric, origmetric, optuni, prettyprintcfg_fn):
        # Time is seconds passed relatively to the search process start.
        log.info("Run cfgid: {} cfgexec: {} check: {} time: {} speedup: {} cc: {} cfg: {} ".format(cfgid,
            cfgsexecuted, ckretcode,
            metric, None if origmetric is None else origmetric/metric,
            "X", prettyprintcfg_fn(searchnodes, cfg)))
    #enddef
#endclass


