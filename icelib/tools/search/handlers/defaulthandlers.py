'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from icelib.util.cmds import Commands

log = logging.getLogger(__name__) 

class DefaultHandler():
    INFO = ""

    def __init__(self):
        pass

    @classmethod
    def run(cls, cmd, timeout=None, limstd=600, limerr=600, _raise=False):
        log.info("Command... {} timeout: {}". format(cmd, timeout))

        retdic = Commands.callCmdDic(cmd, timeout)
        retcode = retdic['returncode']
        stdout = "N/A" if retdic['stdout'] is None else retdic['stdout']
        stderr = "N/A" if retdic['stderr'] is None else retdic['stderr']
        elapsed = retdic['time']

        if _raise and retcode is not None and retcode:
            log.error("{} retcode: {}\nstdout:\n{}\nstderr:\n{}".format(
                cls.INFO, retcode, stdout[-limstd:], stderr[-limerr:]))
            raise RuntimeError("Problem running {} cmd!".format(cls.INFO))

        else:
            log.info("{} Command outcome elapsed: {} retcode: {}\n\tstdout:\n{}\n\tstderr:\n{}".format(
                cls.__name__, elapsed, retcode, stdout[-limstd:], stderr[-limerr:]))

        return retdic
    #endif
#endclass

class DefaultHandlerRaise():
    INFO = ""

    def __init__(self):
        pass

    @classmethod
    def run(cls, cmd, timeout=None, limstd=600, limerr=600):
        ret = DefaultHandler.run(cmd, timeout, limstd, limerr, True)
        return ret
    #enddef
#endclass

class PrebuildHandler(DefaultHandlerRaise):
    INFO = "Prebuild"

class BuildHandler(DefaultHandlerRaise):
    INFO = "Build"

class EvalHandler(DefaultHandlerRaise):
    INFO = "Eval"

class CheckHandler(DefaultHandler):
    INFO = "Check" 

class ResultHandler():

    def __init__(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, type, value, traceback):
        pass

    def run(self, cfgid, cfgsexecuted, cfg, 
            bldres, evalres, chkres, searchnodes, 
            metric, origmetric, optuni, prettyprintcfg_fn):
        # Time is seconds passed relatively to the search process start.
        log.info("Variant result cfgid: {} cfgexec: {} check: {} time: {} speedup: {} cc: {} cfg: {} ".format(cfgid,
            cfgsexecuted, 
            None if chkres is None else chkres['returncode'],
            metric, None if origmetric is None else origmetric/metric,
            "X", prettyprintcfg_fn(searchnodes, cfg)))
    #enddef
#endclass


