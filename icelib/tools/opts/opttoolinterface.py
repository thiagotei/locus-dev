
from abc import ABCMeta, abstractmethod

class AbstractOptTool(AbstractTool):
    """ This is a superclass to all optimization tools.
    """

    __metaclass__ = ABCMeta

    def __init__(self, name):
        AbstractTool.__init__(self, name)
        print "Init OptTools class"
