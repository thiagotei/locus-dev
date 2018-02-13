'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys

log = logging.getLogger("CodeGen")

class CodeGen(object):
    """ . """

    def __init__(self):
        pass

    @staticmethod
    def genCode(parsedsrcfiles, optuni):
        """ Go through the files with annotations and apply the curren sequence. """

        log.info("start")
        #for files
        # Go through each file that has an annotation.
        for filename, srccode in parsedsrcfiles.iteritems():
            # Go through each code region in that file.
            for coreg in srccode:
                # Checks agains if that is annotated.
                if coreg.annotated:
                    space = optuni.getOptSpace(coreg.annotinfo.ident)
                    log.debug("found space {}  in {}.".format(space.name,\
                        filename))
                    # Apply optimizations to code region
                    for optnode in space.traverse():

                        optobj = optnode.val.classptr()
                        optobj.apply(srccode, optnode.val.params, space.name)
                        


            #for space
                #apply opt
        log.info("end")
