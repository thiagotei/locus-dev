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

    def __init__(self, srcname=None, ft=None):
        self.srcfilename = srcname
        self.filetype = ft

    @abstractmethod
    def readandparse(self):
        pass

    @abstractmethod
    def unparseandwrite(self):
        pass

    @abstractmethod
    def annotated(self):
        """This should return only the coderegions annotated. This a backward
        compatibility for the codegen to work sourcecode from regex and cparser.
        Remember that regex/sourcecode also includes coderegions that are not
        annoatated, whereas cparsers/sourcecode only has pointers to the
        annotated coderegions on the AST tree."""
        pass

    @abstractmethod
    def replacePragmaWithPragma(self, crlabel, newpragma):
        """This puts another pragma on top of ICE's pragma."""
        pass

