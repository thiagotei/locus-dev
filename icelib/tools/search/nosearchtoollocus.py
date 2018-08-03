'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

#from icelib.optspace.parameters import Integer, PowerOfTwo, Boolean, Enum
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt,\
    OrBlock, SearchEnum, SearchPowerOfTwo, SearchInteger, RangeExpr, SearchPerm
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor

log = logging.getLogger("NoSearchTool")

class NoSearchTool(object):
    """ This choose one sequence for each optimization space on the optimization
    universe. """

    def __init__(self):
        pass

    @staticmethod
    def getSingleSequence(optuni):
        newoptuni = copy.deepcopy(optuni)
        log.info("Start")

#        for name, ent in optuni:
#            ent.show()

        # go through codseqs, and optseqs as well
        # go to all enum, powertwo, ...
        for name, ent in newoptuni.iteritems():
            ##
            # Call Visitor on these types
            for ty in OrBlock, OptionalStmt, OrStmt:
                visitor = GenericVisitor(ty)
                visitor.visit(ent)

                # Choose the 1st one, and replace
                for p, n in visitor.values:
                        t = next(iter(n))
                        p.replace(n, t)

            ##
            # Call Visitor on these types
            for ty in SearchEnum, SearchPowerOfTwo, SearchInteger, SearchPerm:
                visitor = GenericVisitor(ty)
                visitor.visit(ent)

                # Choose the 1st one, and replace
                for p, n in visitor.values:
                        #n.show()
                        t = next(iter(n))
                        if isinstance(t, RangeExpr):
                            t = next(iter(t))
                        #print "v",t 
                        p.replace(n, t)

            #ent.show()

        log.info("End")
        return newoptuni

    @staticmethod
    def getSingleSequenceDEPRECATED(optuni):

        newoptuni = copy.deepcopy(optuni)

        log.info("New optuni")
        for space in newoptuni:
#            space.name = "Teste123"+space.name
#            log.debug(space)
            for opt in space.traverse():
                for p, v in opt.val.params.iteritems():
#                    log.debug("{}: {} && {}".format(opt.val.name,p,v))
                    if type(v) == PowerOfTwo:
                        opt.val.params[p] = v.min
                    elif type(v) == Integer:
                        opt.val.params[p] = v.min
                    elif type(v) == Boolean:
                        opt.val.params[p] = v.info
                    elif type(v) == Enum:
                        opt.val.params[p] = v[0]
#                log.debug(opt)


        log.info("end")
        return newoptuni





