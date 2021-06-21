'''

@author: thiago
'''

import logging, itertools

log = logging.getLogger(__name__)

class Parameter():

    def __init__(self, paramkey):
        self.paramkey = paramkey
    ##

    def __iter__(self):
        return self
    ##

    def __str__(self):
        return str(self.__class__)+" key: "+self.paramkey
##

class PowerOfTwoParameter(Parameter):

    def __init__(self, key, _min, _max):
        super().__init__(key)
        if (_min & _min-1) != 0:
            raise ValueError("{} is not power of two.".format(_min))

        if (_max & _max-1) != 0:
            raise ValueError("{} is not power of two.".format(_max))

        if _min >= _max:
            raise ValueError('{} >= {}'.format(_min, _max))

        self.min = _min
        self.max = _max
        self.__cur = self.min
    ##

    def __next__(self):
        if self.__cur > self.max:
            raise StopIteration
        else:
            ret = self.__cur
            self.__cur *= 2
            return ret
    ##
##

class IntegerParameter(Parameter):

    def __init__(self, key, _min, _max):
        super().__init__(key)
        if _min >= _max:
            raise ValueError('{} >= {}'.format(being,_max))

        self.min = _min
        self.max = _max
        self.__cur = self.min
    ##

    def __next__(self):
        if self.__cur > self.max:
            raise StopIteration
        else:
            ret = self.__cur
            self.__cur += 1
            return ret
        #
    ##
##

class BooleanParameter(Parameter):

    def __init__(self, key):
        super().__init__(key)
        self.__next = 2 
    ##

    def __next__(self):
        if self.__next == 2:
            self.__next = 1
            return True
        elif self.__next == 1:
            self.__next = 0
            return False
        else:
            raise StopIteration
        #
    ##
##

class EnumParameter(Parameter):

    def __init__(self, key, vallist):
        super().__init__(key)
        self.vallist = vallist
        self.__idx = 0
    ##


    def __next__(self):
        try:
            item = self.vallist[self.__idx]
        except IndexError:
            raise StopIteration()
        self.__idx += 1
        return item
    ##
##

class PermutationParameter(Parameter):
    
    def __init__(self, key, vallist):
        super().__init__(key)
        self.vallist = vallist
        log.info("list: {} {}".format(type(self.vallist), self.vallist))
    ##

    def __iter__(self):
        self.myiter = iter(itertools.permutations(self.vallist))
        return self

    def __next__(self):
        return next(self.myiter)
    ##
##


