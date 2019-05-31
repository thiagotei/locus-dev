'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.util.misc import unwindBackup
from icelib.backend.interpreter import interpreter, topblkinterpreter
from icelib.backend.gencache import GenCache
from icelib.util.exceptions import OptimizationError

log = logging.getLogger("CodeGen")

class CodeGen(object):
    """ . """

    def __init__(self):
        pass

    @staticmethod
    def genCode(parsedsrcfiles, orighashes, optuni, args, combid, fillcache=False):
        """ Go through the files with annotations and apply the curren sequence. """
        undoBackup = []

        log.info("start")

#        log.info(optuni)
       # optuni.show()
#        for ot in optuni.entities():
#            ot.show()

        # Global scope interpretation before code regions and Optseqs are
        # interpreted.
        topblkinterpreter(optuni.topblk)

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
            #allannots = {}
            #for coreg in srccode.annotated():
            #    try:
            #        space = optuni.getoptspace(coreg.label)
            #        if coreg.label not in allannots:
            #            allannots[coreg.label] = space
            #    except KeyError as e:
            #        log.debug("space {}. {}".format(coreg.label, e))
            #        continue
            #    except Exception as e:
            #        log.debug("looking for space {}. "
            #                "{}".format(coreg.label,e))
            #        raise

            #   log.debug("found space {} in {}.".format(space.name,\
            #        filename))
            #endif srccode

            lstcoregs = list(newsrccode.annotated())
            #print "coregs--->",lstcoregs

            # Apply optimizations in all annotations
            # Different code regions with the same name will be optimized at the
            # same time.
            #for annotname, space in allannots.iteritems():
            #for coreg in newsrccode.annotated():
            for coreg in lstcoregs:
                optid = 0
                annotname = coreg.label

                print "====++++", coreg in newsrccode

                try:
                    space = optuni.getoptspace(coreg.label)
                except KeyError as e:
                    log.debug("space {}. {}".format(coreg.label,e))
                    continue
                #

                log.info("=== optimizing space {} in {}.".format(space.name,\
                        filename))
                #name = "bufspace_"+str(combid)+".txt"
                #with open(name,  'w') as bufspace:
                    #bufspace.write("###  Ast fro comb {}".format(combid))
                    #space.show(buf=bufspace)

                print "codegen",coreg.label, id(coreg)
                try:
                    newsrccode = interpreter(space, newsrccode, coreg,
                            orighashes[filename], args, combid)

                except Exception as e:
                    if isinstance(e, OptimizationError):
                        msg = str(e)
                    else:
                        msg = "Failed opt on"
                        log.exception(e)
                        #log.error(e)
                    #endif

                    log.warn("{} file: {} at "
                            "annotation: {}.".format(msg,\
                                filename, annotname))

                    for ud in undoBackup:
                        unwindBackup(ud[1], ud[0])

                    raise
            #endif allannotss

            # In cache mode print out the code regions in the cache dir.
            if fillcache:
               GenCache.fillcache(srccode, newsrccode, args)
            #endif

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
