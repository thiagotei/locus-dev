'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys

from icelib.backend.srccode.writefiles import Writer

log = logging.getLogger("CodeGen")

class CodeGen(object):
    """ . """

    def __init__(self):
        pass

    @staticmethod
    def genCode(parsedsrcfiles, optuni, args, combid):
        """ Go through the files with annotations and apply the curren sequence. """
        undoBackup = []

        log.info("start")
        #for files
        # Go through each file that has an annotation.
        for filename, srccode in parsedsrcfiles.iteritems():
            # Go through each code region in that file.
            newsrccode = srccode
            for coreg in srccode:
                # Checks agains if that is annotated.
                if coreg.annotated:
                    try:
                        space = optuni.getOptSpace(coreg.annotinfo.ident)
                    except KeyError, e:
                        log.debug("space {} has not been found on the"
                        " optimization universe.".format(coreg.annotinfo.ident))
                        continue

                    log.debug("found space {} in {}.".format(space.name,\
                        filename))

                    optid = 0
                    # Apply optimizations to code region
                    for optnode in space.traverse():
                        optobj = optnode.val.classptr()
                        newsrccode = optobj.apply(newsrccode, optnode.val.params,\
                                        space.name, args, combid, optid)
                        optid += 1
                    #endfor
                #endif coreg
            #endfor srccode

            if newsrccode is None:
                log.warn("Error optimizing file {}.".format(filename))
            else:
                log.info("Finished optimizing file {}.".format(filename))
                filetuple = Writer.writesrccode(newsrccode, args)
                if filetuple:
                    undoBackup.append(filetuple)
            #endif
        #endfor parsedsrcfiles

        log.info("end")
        return undoBackup
