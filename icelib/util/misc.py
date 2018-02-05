'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging

log = logging.getLogger("Misc")

def getDynClass(path, class_name):
    try:
#        import imp
#        mod = imp.load_source(class_name, path)
        import importlib
        mod = importlib.import_module(path)
        ret = getattr(mod, class_name)
    except AttributeError, e:
#        err(e, name="/function_exists")
        log.error("getDynClass: AttrErr %s",e)
#        print "getDynClass: AttrErr ",e
#        print "Warning: the name of the module and class should be the same with the file in lower case!"

#        return False
    except Exception, e:
#        err(e, name="ice_main/module_exists")
        log.error("getDynClass: Err %s",e)
#        print "getDynClass: Err ",e
#        print "Warning: the name of the module and class should be the same with the file in lower case!"

    else:
        return ret
