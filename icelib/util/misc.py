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
