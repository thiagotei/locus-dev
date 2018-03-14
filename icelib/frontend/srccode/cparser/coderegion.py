'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys

from icelib.frontend.srccode.coderegioninterface import CodeRegionInterface

log = logging.getLogger("CodeRegionInterface")

class CodeRegion(CodeRegionInterface):
    """ This represents all the code region annotated use when parsing with
    pycparser.
    """

    def __init__(self, name=None, coords=None, atype=None, keys={}):
        super(CodeRegion, self).__init__(name)

        # if loop the coords of the loopi,
        # if a block a tuple of begin and end of coords
        self.coords = coords
        self.type = atype
        self.keys = keys

    def __str__(self):
        ret = []
        ret.append("CodeRegion:")
        for key, var in self.__dict__.iteritems():
            ret.append(str(key)+ ": " + str(var))

        return " ".join(ret)



