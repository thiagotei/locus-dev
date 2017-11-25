
class OptNode:
    """  Basic node class """

    def __init__(self, val):
        self.__next = None
        self.__v = val #opt

    def setNext(self, nxt):
        self.__next = nxt

class OptNodeOr(OptNode):
    """ Represents opts possible """
    
    def __init__(self):
        OptNode.__init__(self, [])
        #self.__optnodes = []

    def addOption(self, option):
        self.__v.append(option)  

    def __getitem__(self, k):
        return self.__v[k]

    def __iter__(self):
        return iter(self.__v)


class OptNodeCond(OptNode):
    """ Holds a sequence of optimizations  """

    def __init__(self, cond=None, trueopnode=None, falseopnode=None):
        OptNode.__init__(self, cond)
        #self.__cond = cond
        self.__true = trueopnode
        self.__false = falseopnode

    def addTrueNode(self, nd):
        self.__true = nd

    def addFalseNode(self, nd):
        self.__false = nd

class OptSpace:
    """ Holds a sequence of optimizations  """

    def __init__(self, name):
        self.__root = None
        self.__last = None
        self.__id = name

    def addOptNode(self, optnode):
        if self.__root == None:
            self.__root = optnode 
            self.__last = optnode
        else:
            self.__last.setNext(optnode)
            self.__last = optnode

    def getId(self):
        return self.__id

class OptUniverse:
    """ Holds a dictionary of OptSpaces. """ 

    def __init__(self, keywords={}):
#        self.__compilers = compilers
#        self.__prebuildcmd = prebuildcmd
#        self.__buildcmd = buildcmd
#        self.__runcmd = runcmd
#        self.__searchtool = searchtool 
#        self.__optspaces = {}
        #self.__tseq_index = 0
        self.__keywords = keywords

    def addOptSpace(self, key, tseq):
        if isinstance(tseq, OptSpace):
            if key in self.__optspaces:
                raise KeyError("This optspace exists already!")
            else:
                self.__optspaces[key] = opts

        else:
            raise TypeError 

    def getKeyword(self, key):
        if key in self.__keywords:
            return self.__keywords[key] 
        else:
            raise KeyError("{} does not exist in the space.".format(key))

#    def getCompilers(self):
#        return self.__compilers

#    def getPrebuildCmd(self):
#        return self.__prebuildcmd

#    def getBuildCmd(self):
#        return self.__buildcmd

#    def getRunCmd(self):
#        return self.__runcmd

    def __str__(self):
        ret = "OptUniverse: \n"
        for k,v in self.__optspaces.iteritems():
            ret = ret + str(v)
        return ret 

#    def __getitem__(self, k):
#        return self.__tuning_seqs[k]

    def __iter__(self):
        return iter(self.__optspaces)



