
from abc import ABCMeta, abstractmethod

class AbstractTool(object):
    """ This is a superclass to all tools for static
        transformations
    """

    __metaclass__ = ABCMeta

    def __init__(self, name):
        print "Init Tools class"
        self.toolname = name
