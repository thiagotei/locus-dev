'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from opttoolinterface import AbstractOptTool
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean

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
            return {}

        @staticmethod
        def getSearchParams():
            #return {'order': Integer, 'type': [Permutation]}
            return {'order': Integer, 'type': [Boolean]}

    class Stripmine(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Stripmine")

        @staticmethod
        def getParams():
            """There are mandatory parameters of the optimizations\
            They do not have anything to search or optimize."""
            return {'loop': Integer}

        @staticmethod
        def getSearchParams():
            """There are parameters related to the search.\
            It depends on the search tool which one are mandatory."""
            return {'min': Integer, 'max': Integer,\
                    'step': Integer, 'type': [Integer, PowerOfTwo]}



    class UnrollAndJam(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("UnrollAndJam")

        @staticmethod
        def getParams():
            return {'loop': Integer}

        @staticmethod
        def getSearchParams():
            return { 'min': Integer, 'max': Integer,\
                    'step': Integer, 'type': [Integer, PowerOfTwo]}

