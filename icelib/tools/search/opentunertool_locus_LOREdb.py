'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os, copy
import argparse
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner import Result

from icelib.backend.codegen import CodeGen
from searchtoolinterface import AbstractSearchTool
from icelib.tools.search.opentunertool_locus import OpenTunerTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor, GenericVisitorWScope
from icelib.frontend.optlang.locus.locusast import ID, FuncCall, Constant
from icelib.util.exceptions import OptimizationError
import icelib.frontend.optlang.locus.optimizer as optimizer

argparser = argparse.ArgumentParser(add_help=False)
argparser.add_argument('--loredb-save',
                        required=False, default=False, action='store_true',
                       help="Save the variants result on the DB.")

logice = logging.getLogger(__name__)

class OpenTunerToolLoredb(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    def __init__(self, iceargs): 
        self.optool = OpenTunerTool(iceargs)
        self.finalresult = self.optool.finalresult
        AbstractSearchTool.__init__(self, "OpenTunerLoreDb")

        logice.info("Number of tests: %d",self.optool.iceargs.ntests)

        MeasurementInterface.__init__(self, self.optool.otargs)

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        optuni = copy.deepcopy(inpoptuni)
        self.queryOpt(optuni, parsedsrcfiles, self.optool.iceargs)
        ret = self.optool.convertOptUni(optuni, parsedsrcfiles, orighashes)
        return ret

    def manipulator(self):
        return self.optool.manipulator()

    def search(self, origmetric=None):
        ret = OpenTunerTool.search_construct(self, self.optool, origmetric)
        return ret
    #enddef

    def save_final_config(self, configuration):
        self.optool.save_final_config(configuration)
        self.finalresult = self.optool.finalresult
    #enddef

    def compile_and_run(self, desired_result, input, limit):
        logice.info("exec")

        #res = self.optool.compile_and_run(desired_result, input, limit)

        cfg = desired_result.configuration.data
        cfg_id = desired_result.configuration_id

        # change back the key of the cfg to integer
        cfgint = {int(key):val for key, val in cfg.iteritems()}

        logice.info("@@@ cfg_id: {} -> {}".format(cfg_id, self.optool._prettyprintcfg(cfg)))
        try:
            # Check searchable variable found is between the range.
            # It is important if searchable variables depends on another
            # searchable variables the values will only be known at this time,
            # at "runtime".
            optimizer.checkBounds(self.optool.searchnodes, cfgint)
        except Exception as e:
            # Code generation failed, go to next!
            #logice.exception(e)
            logice.warn(e)
            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            #self.convertdebug.write("### Cfg {}.\n".format(cfg_id))

            self.optool.convertDesiredResult(cfgint)

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))

            undoList = CodeGen.genCode(self.optool.parsedsrcfiles, 
                    self.optool.orighashes, self.optool.optuni, 
                    self.optool.iceargs, cfg_id)

        except OptimizationError as e:
            return Result(state='ERROR',time=float('inf'))

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        finally:
            # Get all the optimizations executed
            for ent in self.optool.optuni.entities():
                visID = GenericVisitor(FuncCall)
                visID.visit(ent)
                for pa_func, func in visID.values:
                    logice.info("Ent: {} Func name: {}".format(ent.id, func.name))

            # Revert the AST to the original
            self.optool._revert2origsearchnodes()
            logice.debug("Returned the optuni to original state.")
        #end try

        searchobj = self.optool.optuni.search

        OpenTunerTool.buildVariant(searchobj.buildcmd, self.optool.iceargs.output, self.call_program)

        metric,_ = OpenTunerTool.assessVariant(searchobj.runcmd, self.optool.iceargs.output,
                self.optool.iceargs.tfunc, self.call_program)

        ckretcode = OpenTunerTool.checkVariantResult(searchobj.checkcmd, self.call_program)

        OpenTunerTool.variantEpilog(undoList, self.optool.iceargs.output, metric,
                self.optool.origmetric, cfg_id, ckretcode, cfg,
                self.optool.cfgsexecuted, self.optool._prettyprintcfg)

        return Result(time=metric)
    #end def

    @staticmethod
    def queryOpt(optuni, parsedsrcfiles, iceargs):
        ## Get all the query information before going to define the space.
        ## this has not been implemented to be use with multiple code regios using the same label.
        ## FIXME: this needs to be generalized to check for variables on the scope and other query functions.
        for spacename, ent in optuni.iteritems():
            visitor = GenericVisitorWScope(FuncCall)
            visitor.visit(ent)
            for p,n,s in visitor.values:
                #print "FuncCall \\",n.name,"\\", type(n.name)
                if n.name == ID("Query.LoopNestInfo"):
                    #print "+++Found !!!", n, " in ", spacename
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.LoopNestInfo()
                                ret = optobj.apply(v_psf, None, None, spacename, None, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(int, ret.value))
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                #print "ret from LoopNestInfo", ret
                elif n.name == ID("Query.IsPerfectLoopNest"):
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.IsPerfectLoopNest()
                                ret = optobj.apply(v_psf, None, None, spacename, None, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(bool, ret.value))
                elif n.name == ID("Query.IsDepAvailable"):
                    for k_psf, v_psf in parsedsrcfiles.iteritems():
                        for coreg in v_psf:
                            if coreg.label == spacename:
                                from icelib.tools.opts.query import Query
                                optobj = Query.IsDepAvailable()
                                ret = optobj.apply(v_psf, None, None, spacename, iceargs, -1, -1)
                                #print "-",p,"-", type(p),"-", n,"-", type(n)
                                p.replace(n, Constant(bool, ret.value))

                #else:
                #    print "---Not Found"

        ## what if the search variable is inside an if or for and it 
        ## never gets executed because it depends in variable of the code? It should not be in the search.
        ## A simple dead code elimination does the job here.
        for ent in optuni.entities():
            logice.info("DeadCodeElimination Starting on {} ...".format(ent.id.name))
            #ent.show()
            dead = optimizer.DeadCodeElimination(ent)
            dead.execute()
            #ent.show()
            logice.info("DeadCodeElimination Ended on {} ...".format(ent.id.name))
        #endif
    #endif


