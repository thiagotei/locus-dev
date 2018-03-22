'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging, sys

try:
    from lark import Lark
except ImportError as e:
    print "You need to install lark-parser (I've used pip for it)!"
    raise

from icelib.frontend.optlang.optlanginterface import AbstractOptLang
from icelib.util.misc import getDynClass, getOptClass, getToolClass

log = logging.getLogger("LocusParser")

class LocusParser(AbstractOptLang):

    def __init__(self, optfilename):
        if optfilename:
            try:
                optfile = open(optfilename)
            except FileNotFoundError as e:
                log.error("File %s not found.", optfilename)
                raise
            except Exception as e:
                raise

    def genOptUni(self):
        pass


