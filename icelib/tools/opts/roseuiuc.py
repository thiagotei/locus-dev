'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo,\
Permutation, Boolean

log = logging.getLogger("RoseUiuc")

class RoseUiuc(AbstractOptTool):
    """ The class has nested classes that represent the optimizations.
        The Params of the optimizaton class represents info to the optimization
        that are fixed. The SearchParams represents infos that can be searched
        through.
        They have a method with a dict that inform types for each case.
        The SearchParams type must be a list a must have  a field 'type' with
        the possible types of the search parameters. 
        The Param type must be unique (no in a list).
    """
    def __init__(self):
#        AbstractOptTool.__init__(self, "RoseUiuc")
        log.debug("RoseUiuc init")

    class Interchange(AbstractOptToolOpt):

#REMOVE        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Interchange")

        @staticmethod
        def getParams():
            return {}

        @staticmethod
        def getSearchParams():
            # The param order should come as string but the search is
            # used as boolean.
            return {'order': str}
            #return {'order': Integer, 'type': [Permutation]}

        @staticmethod
        def getSearchTypes():
            return {'order': [Boolean]}

        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass

    class Stripmine(AbstractOptToolOpt):

#REMOVE        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Stripmine")

        @staticmethod
        def getParams():
            """There are mandatory parameters of the optimizations\
            They do not have anything to search or optimize. 
            The type is the type of the search."""
            return {'loop': int, 'type': str}

        @staticmethod
        def getSearchParams():
            """There are parameters related to the search.\
            It depends on the search tool which one are mandatory.
            This is the type required by the tool."""
            return {'factor': int}

        @staticmethod
        def getSearchTypes():
            """This is the type used to decribe the optimization space."""
            """1st one is the defaut."""
            return {'factor': [Integer, PowerOfTwo]}

        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass


    class UnrollAndJam(AbstractOptToolOpt):

#REMOVE        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("UnrollAndJam")

        @staticmethod
        def getParams():
            return {'loop': int, 'type': str }

        @staticmethod
        def getSearchParams():
            return {'factor': int}

        @staticmethod
        def getSearchTypes():
            return {'factor': [Integer, PowerOfTwo]}
        
        @staticmethod
        def apply(srccode):
            log.debug("start")
            pass

