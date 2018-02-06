'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from opttoolinterface import AbstractOptTool
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation

log = logging.getLogger("RoseUiuc")

class RoseUiuc(AbstractOptTool):

    def __init__(self):
#        AbstractOptTool.__init__(self, "RoseUiuc")
        log.debug("RoseUiuc init")

    class Interchange(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Interchange")

        @staticmethod
        def getParams():
            return {'order': Integer, 'type': [Permutation]}

    class Stripmine(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Stripmine")
        
        @staticmethod
        def getParams():
            return {'loop': Integer, 'min': Integer, 'max': Integer,\
                    'step': Integer, 'type': [Integer, PowerOfTwo]}


    class UnrollAndJam(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("UnrollAndJam")

        @staticmethod
        def getParams():
            return {'loop': Integer, 'min': Integer, 'max': Integer,\
                    'step': Integer, 'type': [Integer, PowerOfTwo]}

