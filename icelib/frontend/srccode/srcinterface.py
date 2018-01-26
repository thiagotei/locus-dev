'''

@author: thiago

'''

class SourceCode(object):
    ''' This represents source code that can have places for optimizations.'''


    def __init__(self):
        self.code_seq = []

    def addOptCodeRegion(self,cr):
        self.code_seq.append(cr)
