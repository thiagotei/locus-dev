'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:
import sys
import logging

log = logging.getLogger("Misc")

def getDynClass(path, class_name):
    try:
        import importlib
        mod = importlib.import_module(path)
        ret = getattr(mod, class_name)
    except AttributeError, e:
        log.error("AttrErr {}".format(e))
    except Exception, e:
        log.error("Loading Tool Class {}. {}".format(class_name, e))
    else:
        return ret

def getToolClass(path, classname):
    # Loading the tool module and class (eg. RoseUiuc, Pips)
    try:
        toolclass = \
                getDynClass(path+classname.lower(),\
                classname)
    except AttributeError, e:
        attrs = [attr for attr in dir(toolmodule) if not \
                attr.startswith('_') ]
        log.error("Attr Error %s. Attrs found are %s.",\
                e, attrs)
    except Exception, e:
        log.error("Loading Opt Class {}. {}".format(classname, e))
        sys.exit(1)

    return toolclass

def getOptClass(toolclass, optname):
    try:
        optclass = getattr(toolclass, optname)
    except Exception, e:
        log.error("%s", e)
        sys.exit(1)
    return optclass

def readBuffer(filename):
    with open(filename,'r') as f:
        ret = f.read()
    return ret

def unwindBackup(nameorig, nametarget):
    try:
        os.rename(nameorig, nametarget)
    except Exception, e:
        log.error("{}".format(e))
        sys.exit(1)
