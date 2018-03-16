'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, itertools

from icelib.frontend.srccode.srcinterface import SourceCodeInterface
from icelib.frontend.srccode.regex.annotparser import AnnotParser
from icelib.frontend.srccode.regex.coderegionannot import CodeRegionAnnot
from icelib.backend.srccode.writer import Writer
from icelib.util.constants import stringCodeType

log = logging.getLogger("SourceCode")

class SourceCode(SourceCodeInterface, Writer):
    ''' This represents source code that can have places for optimizations.'''

    def __init__(self, name=None, ft=None):
        SourceCodeInterface.__init__(self, name, ft)
        self.__code_seq = []

    def addCodeRegion(self, cr, index=None):
        ''' If no index provided is equivalent to append. '''
        pos = len(self.__code_seq) if index is None else index
        self.__code_seq.insert(pos, cr)

#   def addCodeRegionIndex(self,cr,pos):
#       self.__code_seq.insert(pos,cr)

    def replaceCodeRegion(self, oldcr, newcr):
        index = self.getCodeRegionIndex(oldcr)
        self.__code_seq[index] = newcr

    def deleteCodeRegion(self, cr):
        index = self.getCodeRegionIndex(cr)
        del self.__code_seq[index]

    def addBeforeCodeRegion(self,newcr,oldcr):
        index = self.getCodeRegionIndex(oldcr)
        self.addCodeRegion(newcr, index)

    def addAfterCodeRegion(self,newcr,oldcr):
        index = self.getCodeRegionIndex(oldcr)
        self.addCodeRegion(newcr, index+1)

    def getCodeRegionIndex(self,cr):
        ret = [i for i,x in enumerate(self.__code_seq) if cr == x]
        length = len(ret)
        if length > 1:
            log.warn("found multiple - {} - coderegions equal.".format(len(ret)))
            raise LookupError
        elif length < 1:
            raise IndexError
        return ret[0]
#       tmp = self.__code_seq.index(cr)
#       while tmp:
#           ret.append(tmp)
#           tmp = 
#       return self.__code_seq.index(cr)

    #FIXED This does not work when they have different number of coderegions. 
    # Very often code regions are added to srccode as optimizations occur.
    # Reimplement this by checking only the annotated regions.
    def makeMetadataCoherent(self, other):
        if self.srcfilename <> other.srcfilename:
            self.srcfilename = other.srcfilename
        if self.filetype <> other.filetype:
            self.filetype = other.filetype
        
        selfcrannoted = []
        for secr in self.__code_seq:
            if secr.annotated:
                selfcrannoted.append(secr)

        othercrannoted = []
        for otcr in other.__code_seq:
            if otcr.annotated:
                othercrannoted.append(otcr)

        # Just check metadata of the code regions
        for secr, otcr in itertools.izip(selfcrannoted, othercrannoted):
            if not secr.check(otcr):
                log.warn("coderegions are different!")
#               return False

    def dumpAll(self):
        for c in self.__code_seq:
            print c

    def __iter__(self):
        return self.__code_seq.__iter__()

    def __str__(self):
        ret = ""
        for c in self.__code_seq:
            ret = ret + str(c)
        return ret
#       return "SourceCode being called!"

    def __getitem__(self, key):
        return self.__code_seq[key]

    def annotated(self):
        return itertools.ifilter(lambda cr: cr.annotated, self.__code_seq)

    def readandparse(self):
        # reading the file
        with open(self.srcfilename, 'r') as f:
            srccodebuf = f.read()

        try:
            AnnotParser.parser(srccodebuf, self.filetype, self)
        except Exception as e:
            log.error("Problem parsing the file %s - %s .", self.srcfilename, e )
            raise
        else:
            log.debug("{} is of filetype {}.".format(self.srcfilename,
                stringCodeType(self.filetype)))

    def unparseandwrite(self, writefunc):
        log.debug("{} is of filetype {}.".format(self.srcfilename,
            stringCodeType(self.filetype)))
        buf = ""
        for coreg in self:
            buf += coreg.getCodeString(self.filetype)

        return writefunc(buf)

    def replacePragmaWithPragma(self, tgtpragmalbl, newpragma):
        addpragmabefore = []
        for coreg in self.annotated():
            if coreg.label == tgtpragmalbl:
                addpragmabefore.append(coreg)

        for coreg in addpragmabefore:
            newcoreg = CodeRegionAnnot(newpragma, False, None, 0, None)
            self.addBeforeCodeRegion(newcoreg, coreg)
            coreg.printannot = False

    def replacePragmaWithLabel(self, tgtpragmalbl, newlabel):
        raise NotImplementedError()

    def addLabelLoop(self, tgtpragmalbl, newlabelname, pos="0"):
        """Not impossible to implement this using the regex for pos different
        than "0", or the outermost loop.
        """
        raise NotImplementedError

    def addPragmaLoop(self, tgtpragmalbl, newpragma, pos="0"):
        """Not impossible to implement this using the regex for pos different
        than "0", or the outermost loop.
        """
        raise NotImplementedError

