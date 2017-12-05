'''

@author: thiago
'''

def getDynClass(path, class_name):
    try:
#        import imp
#        mod = imp.load_source(class_name, path)
        import importlib
        mod = importlib.import_module(path)
        ret = getattr(mod, class_name)
    except AttributeError, e:
#        err(e, name="/function_exists")
		print "getDynClass: AttrErr ",e
#        return False
    except Exception, e:
#        err(e, name="ice_main/module_exists")
		print "getDynClass: Err ",e
    else:
        return ret
