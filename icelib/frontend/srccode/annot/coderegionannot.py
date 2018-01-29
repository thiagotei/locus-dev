'''

@author: thiago

'''

class CodeRegionAnnot(object):
    ''' This represents source code that can have annotations to express places for optimizations.'''

    def __init__(self, buf=None, annted=False, lstart=None, lend=None, annotinfo=None):
        self.buffer = buf 
        self.linestart = lstart
        self.lineend = lend
        self.annotated = annted
        self.annotinfo = anninfo

