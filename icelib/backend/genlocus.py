'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, os

from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_CXX,\
ICE_CODEFILE_F, ICE_CACHE_DIR_NAME
from icelib.frontend.optlang.locus.locusast import CodeRegDef, OptSeqDef

log = logging.getLogger("GenLocus")

class GenLocus(object):
    """ Generate locus file used specially by search mode with the best variant
    and cache mode with the saved optimizations. """

    @staticmethod
    def cacheoption(dictcoderegs, filename):
        log.debug("start")

        with open(filename, 'w') as fout:
            for label, altdescpath in dictcoderegs.iteritems():
                buf ="CodeReg "+label+" {\n"
                buf+="\tBuiltins.Altdesc(source=\""+altdescpath+"\");\n"
                buf+="}\n"
                fout.write(buf)

        log.debug("end")

    @staticmethod
    def searchmode(optuni, filename):
        log.debug("start")

        def _printA(prol, symname, symobj):
            buf = prol
            buf += symname + " {"
            buf += str(symobj.body)
            buf += "\n"
            buf += "}\n\n"
            return buf

        if optuni is None:
            log.warn("Gen Locus not successful! Optuni is None.")
            return False

        with open(filename, 'w') as fout:
            for symname, symobj in optuni.iteritems():
                #symobj.show()
                if isinstance(symobj, CodeRegDef):
                    buf = _printA("CodeReg ", symname, symobj)
                elif isinstance(symobj, OptSeqDef):
                    val = symname + "()"
                    if symobj.args is not None:
                        val = symname + str(symobj.args)
                    buf = _printA("OptSeq ", val, symobj)
                else:
                    buf = str(symname)+" = "+str(symobj)+";\n"

                fout.write(buf)

        log.debug("end")
        return True
