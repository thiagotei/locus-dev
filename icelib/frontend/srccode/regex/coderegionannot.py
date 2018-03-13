'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:
import logging, sys

from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_CXX,\
ICE_CODEFILE_F, stringCodeType
from icelib.frontend.srccode.coderegioninterface import CodeRegionInterface

log = logging.getLogger("CodeRegionAnnot")

class CodeRegionAnnot(CodeRegionInterface):
    ''' This represents source code that can have annotations to express places for optimizations.'''

    def __init__(self, buf=None, annted=False, lstart=None, lend=None,\
            annotinfo=None):
        super(CodeRegionAnnot, self).__init__(annotinfo.ident if annotinfo
                else None)
        self.buffer = buf
        self.linestart = lstart
        self.lineend = lend
        self.annotated = annted
        self.annotinfo = annotinfo
        self.printannot = True
    
    def __str__(self):
        ret = "===\n"
        for key, var in self.__dict__.iteritems():
            ret = ret + str(key) + ": " + str(var) + "\n"
        return ret

    def getCodeString(self, typefile):
    #   log.debug("filetype {}".format(stringCodeType(typefile)))
        if self.annotated and self.printannot:
            annotid  = "undef"
            endannot = "undef"
            if self.annotinfo.type == Annot.BLOCK:
                annotid = "block="+self.annotinfo.ident
                endannot = "endblock"
            elif self.annotinfo.type == Annot.LOOP:
                annotid = "loop="+self.annotinfo.ident
                endannot = "endloop"
            else:
                log.error("Annotation type unrecognized.")
                sys.exit(1)

            precode = "undef"
            poscode = "undef"
            if typefile == ICE_CODEFILE_C or \
                typefile == ICE_CODEFILE_CXX:
                precode = "#pragma @ICE "+ annotid  +'\n'
                poscode = "#pragma @ICE "+ endannot +'\n'
            elif typefile == ICE_CODEFILE_F:
                precode = "! @ICE " + annotid  + "\n"
                poscode = "! @ICE " + endannot + "\n"
            else:
                log.error("Typefile unrecognized.")
                sys.exit(1)

            return precode + self.buffer + poscode

        else:
            return self.buffer

    def check(self, other):
        res = True
        if self.annotated <> other.annotated:
            log.warn("annotated attr is different! {} vs "
                    "{}".format(self.annotated,other.annotated))
            res = False
#           print self
#           print "***"
#           print other
#           print "==="
#           return False
        if self.annotinfo:
            res =  self.annotinfo.check(other.annotinfo)
            if res == False:
                log.warn("annotinfo is different! {} vs "
                    "{}".format(self.annotinfo,other.annotinfo))
        return res

class Annot(object):
    '''This represents the annotation on source code 
        Ident is the name of the annotation and the type could be loop or block.
        The annotation might accept other info that will be put in a dict.
    '''
    LOOP=0
    BLOCK=1

    def __init__(self, ident, itype, keys):
        self.ident = ident
        self.type = itype
        self.keys = keys

    def check(self, other):
        res = True
        if other is None:
            log.error("the other is None.")
            return False
        if self.ident <> other.ident:
            log.warn("annot id different! {} vs "
                    "{}".format(self.ident,other.ident))
            res = False
        if self.type <> other.type:
            log.warn("annot type different! {} vs "
                    "{}".format(Annot.getTypeStr(self.type),Annot.getTypeStr(other.type)))
            res = False
        return res

    @staticmethod
    def getTypeStr(itype):
        vartmp = "undef"
        if itype == Annot.LOOP:
            vartmp = "LOOP"
        elif itype == Annot.BLOCK:
            vartmp = "BLOCK"
        return vartmp

    def __str__(self):
        trail = " " #"\n"
        lead = "" #"\t"
        ret = trail
        for key, var in self.__dict__.iteritems():
            vartmp = var
            if key == "type":
                if self.type == Annot.LOOP:
                    vartmp = "LOOP"
                elif self.type == Annot.BLOCK:
                    vartmp = "BLOCK"
            ret = ret + lead + str(key) + ": " + str(vartmp) + trail
        return ret
