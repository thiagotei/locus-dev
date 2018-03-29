'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.optspace.parameters import Integer, PowerOfTwo, Boolean, Enum
from icelib.frontend.optlang.locus.locusast import OrStmt, OptionalStmt, OrBlock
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

#        for optspace in optuni.optspaces():
#            optspace.show()

        # TODO go through optseqs as well
        #TODO go to all enum, powertwo, ...
        for optspace in newoptuni.optspaces():
            ##
            # Call Visitor of ORBlock
            visitor = GenericVisitor(OrBlock)
            visitor.visit(optspace)

            # Choose the 1st one, and replace
            for p, n in visitor.values:
                    p.replace(n, n[0])

            ##
            # Call Visitor for OptionalStmt
            visitor = GenericVisitor(OptionalStmt)
            visitor.visit(optspace)

            # Execute all optionals, so 
            # replace the OptionalStmt node by its stmt 
            for p, n in visitor.values:
                    p.replace(n, n.stmt)

            ##
            # Call Visitor for ORStmt
            visitor = GenericVisitor(OrStmt)
            visitor.visit(optspace)

            # Choose the 1st one, and replace
            for p, n in visitor.values:
                    p.replace(n, n[0])

            optspace.show()

        # The order should select blocks, stmts, and then parameter.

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





