'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.util.misc import unwindBackup
from icelib.backend.interpreter import interpreter
from icelib.backend.gencache import GenCache

log = logging.getLogger("CodeGen")

class CodeGen(object):
    """ . """

    def __init__(self):
        pass

    @staticmethod
    def genCode(parsedsrcfiles, optuni, args, combid, fillcache=False):
        """ Go through the files with annotations and apply the curren sequence. """
        undoBackup = []

        log.info("start")

#        log.info(optuni)
       # optuni.show()
#        for ot in optuni.entities():
#            ot.show()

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
                #name = "bufspace_"+str(combid)+".txt"
                #with open(name,  'w') as bufspace:
                    #bufspace.write("###  Ast fro comb {}".format(combid))
                    #space.show(buf=bufspace)
                try:
                    newsrccode = interpreter(space, newsrccode, args, combid)
                except Exception as e:
                    retexc = e.args
                    #FIXME creating a expception class for this!
                    if len(e.args) == 3:
                        log.error("{}\nSTDOUT:\n{}\nSTDERR:\n{}\n".format(e.args[0],e.args[1],e.args[2]))
                        retexc = e.args[0]
                    else:
                        if args.debug:
                            log.exception(e)
                        else:
                            log.error(e)
                    #endif

                    log.warn("Failed opt on file - {} - at "
                            "annotation - {}. len {}".format(\
                                filename, annotname, len(e.args)))

                    for ud in undoBackup:
                        unwindBackup(ud[1], ud[0])

                    raise Exception(retexc)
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
