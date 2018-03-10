'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import sys

from icelib.tools.opts.opttoolinterface import AbstractOptToolOpt
from icelib.optspace.parameters import Parameter, Integer, PowerOfTwo, Boolean

class OptTool:
    """ Optimization tool class """
    
    def __init__(self, name="Empty", params={}, classptr=AbstractOptToolOpt):
        self.name = name
        self.params = params
        self.classptr = classptr

    def __str__(self):
        return "OptTool: "+str(self.name)+" params: "+str(self.params)

class OptNode:
    """  Basic node class """
    
    __cur = None
    
    def __init__(self, val):
        self.__prev = None
        self.__next = None
        self.val = val #opt

    def setPrev(self, prev):
        self.__prev = prev

    def getPrev(self):
        return self.__prev

    def setNext(self, nxt):
        self.__next = nxt

    def getNext(self):
        return self.__next

    def next(self):
        print self, " -> ", self.__next
        OptNode.__cur = self.__next
        if self.__next:
            print "next not null"
            return self.__next
        else:
            raise StopIteration

#    def __iter__(self):
#        yield self
#        yield self.__next
#
    def __str__(self):
#        print "optnode __str__"
        return "OptNode: "+str(self.val)

class OptNodeOr(OptNode):
    """ Represents opts possible """
    
    def __init__(self):
        OptNode.__init__(self, [])
        #self.__optnodes = []

    def addOption(self, option):
        self.__v.append(option)  

    def __getitem__(self, k):
        return self.__v[k]

#    def __iter__(self):
#        return iter(self.__v)


class OptNodeCond(OptNode):
    """ Holds a sequence of optimizations in the true side and on the else  """

    def __init__(self, cond=None, trueopnode=None, falseopnode=None):
        OptNode.__init__(self, cond)
        #self.__cond = cond
        self.__truebegin = trueopnode
        self.__trueend = trueopnode
        self.__falsebegin = falseopnode
        self.__falseend = falseopnode

    def addTrueNode(self, nd):
        if self.__trueend and self.__truebegin:
            self.__trueend.setNext(nd)
        else:
            self.__truebegin = nd
        self.__trueend = nd

    def addFalseNode(self, nd):
        if self.__falseend and self.__falsebegin:
            self.__falseend.setNext(nd)
            self.__falseend = nd
        else:
            self.__falsebegin = nd
            self.__falseend = nd

    def setNext(self, nd):
        if self.__trueend:
            self.__trueend.setNext(nd)
        if self.__falseend:
            self.__falseend.setNext(nd)
        OptNode.setNext(self, nd)

class OptSpace:
    """ Holds a sequence of optimizations  """

    def __init__(self, name):
        self.__root = None
        self.__last = None
        self.__traverse = None #Used by iterator to traverse the optspace
        self.name = name

    def addOptNode(self, optnode):
        if self.__root == None:
            self.__root = optnode 
            self.__last = optnode
        else:
            optnode.setPrev(self.__last)
            self.__last.setNext(optnode)
            self.__last = optnode

    def delOptNode(self, optnode):
        if self.__root <> None:
            prevo = optnode.getPrev()
            nexto = optnode.getNext()
            if prevo:
                prevo.setNext(nexto)

            if nexto:
                nexto.setPrev(prevo)

            if self.__root == optnode:
                self.__root = nexto

            if self.__last == optnode:
                self.__last = prevo

    def __str__(self):
        ret = self.name + ":"
#        for t in self.traverse():
#            ret = ret + str(t)
        return ret 

    def traverse(self):
        #print "OptSpace traverse" 
        self.__traverse = self.__root
        while True:
            yield self.__traverse
            if self.__traverse.getNext():
                self.__traverse = self.__traverse.getNext()
            else:
                raise StopIteration

#    def __iter__(self):
#        print "OptSpace __iter__"
#        self.__traverse = self.__root
#        __list_item = self.__root
        #return self.__root
        #return self

#    def next(self):
#        print "OptSpace next "
#        sys.stdout.flush()
#        raise StopIteration
#        self.__traverse = self.__root
#        while True:
#            print "Fofo ",self.__traverse
#            sys.stdout.flush()
#            yield self.__traverse
#            if self.__traverse.getNext():
#                self.__traverse = self.__traverse.getNext()
#                print "Gaga ",self.__traverse
#                sys.stdout.flush()
#            else:
#                raise StopIteration

#        if self.__traverse:
#            cur = self.__traverse
#            self.__traverse = self.__traverse.getNext()
#            print "OptSpace next ret "
#            return cur
#        else:
#            raise StopIteration

class OptUniverse:
    """ Holds a dictionary of OptSpaces. """ 

    def __init__(self, keywords={}, se=None):
        self.__keywords = keywords
        self.__optspaces = {}
        self.search = se

    def addOptSpace(self, key, opts):
        if isinstance(opts, OptSpace):
            if key in self.__optspaces:
                raise KeyError("This optspace exists already!")
            else:
                self.__optspaces[key] = opts

        else:
            raise TypeError 
    
    def getOptSpaceNames(self):
        return self.__optspaces.keys()

    def getKeyword(self, key):
        if key in self.__keywords:
            return self.__keywords[key] 
        else:
            raise KeyError("{} does not exist in the space.".format(key))

    def getOptSpace(self, name):
        if name in self.__optspaces:
            return self.__optspaces[name] 
        else:
            raise KeyError("OptSpace {} does not exist in the space.".format(name))
    
    def __str__(self):
        ret = "#####\t"+"OptUniverse: \n"
        for space in self.__optspaces.itervalues():
            ret = ret + str(space) + "\n"
            for opt in space.traverse():
                ret = ret + str(opt) + "\n"
        return ret 

#    def __getitem__(self, k):
#        return self.__tuning_seqs[k]

    def __iter__(self):
#        print "OptUniverse __iter__"
        #return iter(self.__optspaces.itervalues())
        return self.__optspaces.itervalues()


class Search():
    ''' Holds the search object info '''

    def __init__(self, prebuildcmd=None, measureorig=None, buildcmd=None, buildoptions=None, runcmd=None):
        self.prebuildcmd = prebuildcmd # Executed before the tuning starts.
        self.measureorig = measureorig
        self.buildcmd = buildcmd # Executed for each variant. (e.g. make realclean;  make CC={compiler} COPT={params})
        self.buildoptions = buildoptions # options such as compiler and flags are put here and keywords should match the buildcmd (e.g. {'icc': {'params': {'-O': {'default': 3, 'max': 3, 'min': 0}}}, 'gcc': {'params': {'-O': {'default': 3, 'max': 3, 'min': 0}}}}).
        self.runcmd = runcmd # Executed for each variant.

