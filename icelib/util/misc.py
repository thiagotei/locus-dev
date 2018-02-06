'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging

log = logging.getLogger("Misc")

def getDynClass(path, class_name):
    try:
        import importlib
        mod = importlib.import_module(path)
        ret = getattr(mod, class_name)
    except AttributeError, e:
        log.error("getDynClass: AttrErr %s",e)
    except Exception, e:
        log.error("getDynClass: Err %s",e)
    else:
        return ret
