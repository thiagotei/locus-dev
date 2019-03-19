'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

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

    @abstractmethod
    def search(self, origmetric=None):
        pass
