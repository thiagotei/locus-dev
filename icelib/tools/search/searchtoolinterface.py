'''

@author: thiago
'''

from abc import ABCMeta, abstractmethod

from ..toolsinterface import AbstractTool

class AbstractSearchTool(AbstractTool):
    """ This is a superclass to all optimization tools.
    """
    __metaclass__ = ABCMeta

    def __init__(self, name):
        AbstractTool.__init__(self, name)
        print "Init OptTools class"

    @abstractmethod
    def convertOptUni(self, optuni):
        pass
