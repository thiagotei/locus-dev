'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, itertools
from abc import ABCMeta, abstractmethod

log = logging.getLogger("SourceCodeInterface")

class SourceCodeInterface(object):
    ''' This represents source code that can have places for optimizations.'''

    __metaclass__ = ABCMeta

    def __init__(self, name=None, ft=None):
        # Represents a list of code regions
        self.__code_regions = []
        self.srcfilename = name
        self.filetype = ft

    @abstractmethod
    def readandparse(self):
        pass

    @abstractmethod
    def unparseandwrite(self):
        pass
