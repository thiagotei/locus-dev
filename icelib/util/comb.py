'''

@author: thiago
'''

from icelib.util.globals import *

class Combs:

    def __init__(self):
        pass

    # Input: receive list of lists
    # Output: All combinations of all elements of the sublists
    # Example: input=[[1,2,3],[4,5,6]]
    @staticmethod
    def genCombinations(list_variations):
        variations = list_variations

        result = [[]]
        for x in variations:
            t = []
            for y in x:
                for i in result:
                    t.append(i+[y])
            result = t

#        debug("[genCombinations] %s " % result)
        return result

