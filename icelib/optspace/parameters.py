'''
@author: Thiago
'''

class Parameter:
    """ Base class for parameter. They are used by the each optimization tool to define the space of search for each optmization. 
    The search tool interface has to have a map from this to their own space."""

class Primitive(Parameter):
    """ Base class for primitive parameter """
    def __init__(self, _min, _max):
        self.min = _min
        self.max = _max

class Integer(Primitive):
    """ Range of integer values """

class Float(Primitive):
    """ Range of float values """

class ScaledNumeric(Primitive):
    """ Base class for special range of values """

class PowerOfTwo(ScaledNumeric):
    """ Integer range power of two"""

class Complex(Parameter):
    """Base class for complex parameters """

class Boolean(Complex):
    """ Boolean parameter. """ 
