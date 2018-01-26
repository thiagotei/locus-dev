'''
@author: Thiago Teixeira
'''

from abc import ABCMeta, abstractmethod

class AbstractOptFrontend(object):

    __metaclass__ = ABCMeta

    def __init__(self):
        super().__init__()

    @abstractmethod
    def genOptUni(self):
        '''All subclass must convert their input to ICE's optimization space.'''
        pass
