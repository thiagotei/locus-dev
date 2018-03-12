'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys

from icelib.util.misc import unwindBackup

from icelib.backend.srccode.regex.writefiles import Writer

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

            #FIXED We should get annotation in file and loop over
            #that. Not loop over codereg. if there are the same annotation with
            #in different code regions this will apply all the tranformations n
            #times on the same file.
            allannots = {}
            for coreg in srccode:
                # Checks agains if that is annotated.
                if coreg.annotated:
                    try:
                        space = optuni.getOptSpace(coreg.annotinfo.ident)
                        if coreg.annotinfo.ident not in allannots:
                            allannots[coreg.annotinfo.ident] = space
                    except KeyError, e:
                        log.debug("space {}. {}".format(coreg.annotinfo.ident, e))
                        continue
                    except Exception, e:
                        log.debug("looking for space {}. "
                                "{}".format(coreg.annotinfo.ident,e))
                        raise

                    log.debug("found space {} in {}.".format(space.name,\
                        filename))
                #endif coreg.annotated
            #endif srccode

            # Apply optimizations in all annotations
            # Different code regions with the same name will be optimized at the
            # same time.
            for annotname, space in allannots.iteritems():
                optid = 0
                log.debug("optimizing space {} in {}.".format(space.name,\
                        filename))

                # Apply optimizations to code region
                for optnode in space.traverse():
                    optobj = optnode.val.classptr()
                    try:
                        newsrccode = optobj.apply(newsrccode, optnode.val.params,\
                                    space.name, args, combid, optid)
                    except Exception, e:
                        # If one optimization fail undo all files and
                        # return. So it is possible to go to the next
                        # sequence. 
                        log.warn("Failed opt - {} - on file - {} - at "
                                "annotation - {}.".format(optnode.val.name,\
                                    filename, annotname))

                        for ud in undoBackup:
                            unwindBackup(ud[1], ud[0])

                        raise
                    finally:
                        optid += 1

                #endfor space.traverse
            #endif allannots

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
