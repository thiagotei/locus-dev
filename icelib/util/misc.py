'''

@author: thiago
'''
                   
from os import listdir
from icelib.util.globals import *

def unwindRename(nameOrig, nameTarget):
    try:
        os.rename(nameOrig, nameTarget)

    except Exception, e:
        exit(str(e),1,True)

def module_exists(pathname):
    try:
        import imp
        imp.load_source("", pathname)
    except ImportError, e:
        err(e, name="ice_main/module_exists")
        return False
    except Exception, e:
        err(e, name="ice_main/module_exists")
    else:
        return True

def function_exists(pathname, func_name):
    try:
        import imp
        mod = imp.load_source("", pathname)
        getattr(mod, func_name)
    except AttributeError, e:
        err(e, name="ice_main/function_exists")
        return False
    except Exception, e:
        err(e, name="ice_main/module_exists")
    else:
        return True

