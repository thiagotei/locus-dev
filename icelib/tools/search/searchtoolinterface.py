'''

@author: thiago
'''

import logging
from abc import ABCMeta, abstractmethod

from ..toolinterface import AbstractTool

log = logging.getLogger("AbstractSearchTool")

class AbstractSearchTool(AbstractTool):
    """ This is a superclass to all optimization tools.
    """
    __metaclass__ = ABCMeta

    def __init__(self, name):
        AbstractTool.__init__(self, name)
        log.debug("Init SearchTool class")

    @abstractmethod
    def convertOptUni(self, optuni):
        pass
