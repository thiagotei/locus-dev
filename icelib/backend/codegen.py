'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.util.misc import unwindBackup
from icelib.backend.interpreter import interpreter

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

            # Save the original version to be used by future 
            # code variants.
            newsrccode = copy.deepcopy(srccode)

            #FIXED We should get annotation in file and loop over
            #that. Not loop over codereg. if there are the same annotation with
            #in different code regions this will apply all the tranformations n
            #times on the same file.
            allannots = {}
            for coreg in srccode.annotated():
                try:
                    space = optuni.getoptspace(coreg.label)
                    if coreg.label not in allannots:
                        allannots[coreg.label] = space
                except KeyError as e:
                    log.debug("space {}. {}".format(coreg.label, e))
                    continue
                except Exception as e:
                    log.debug("looking for space {}. "
                            "{}".format(coreg.label,e))
                    raise

                log.debug("found space {} in {}.".format(space.name,\
                    filename))
            #endif srccode

            # Apply optimizations in all annotations
            # Different code regions with the same name will be optimized at the
            # same time.
            for annotname, space in allannots.iteritems():
                optid = 0
                log.debug("optimizing space {} in {}.".format(space.name,\
                        filename))
                try:
                    interpreter(space)
                except Exception as e:
                    log.warn("Failed opt - {} - on file - {} - at "
                            "annotation - {}.".format("Unavailable",\
                                filename, annotname))

                    for ud in undoBackup:
                        unwindBackup(ud[1], ud[0])

                    raise
            #endif allannotss
                # Apply optimizations to code region
#                for optnode in space.traverse():
#                    optobj = optnode.val.classptr()
#                    try:
#                        newsrccode = optobj.apply(newsrccode, optnode.val.params,\
#                                    space.name, args, combid, optid)
#                    except Exception as e:
                        # If one optimization fail undo all files and
                        # return. So it is possible to go to the next
                        # sequence. 
#                        log.warn("Failed opt - {} - on file - {} - at "
#                                "annotation - {}.".format(optnode.val.name,\
#                                    filename, annotname))
#
#                        for ud in undoBackup:
#                            unwindBackup(ud[1], ud[0])
#
#                        raise
#                    else:
#                        optid += 1

                #endfor space.traverse

            if newsrccode is None:
                log.warn("Error optimizing file {}.".format(filename))
            else:
                log.info("Finished optimizing file {}.".format(filename))
                filetuple = newsrccode.writeoutput(args)
                if filetuple:
                    undoBackup.append(filetuple)
            #endif
        #endfor parsedsrcfiles

        log.info("end")
        return undoBackup
