'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os, copy
import argparse, time
import opentuner

from opentuner.measurement import MeasurementInterface
from opentuner import Result

from icelib.backend.codegen import CodeGen
from searchtoolinterface import AbstractSearchTool
from icelib.tools.search.opentunertool_locus import OpenTunerTool
from icelib.util.constants import ICE_OUTPUT_MODE_STDOUT
from icelib.frontend.optlang.locus.locusvisitor import GenericVisitor, GenericVisitorWScope
from icelib.frontend.optlang.locus.locusast import ID, FuncCall, Constant, Argument
from icelib.util.exceptions import OptimizationError
from icelib.backend.interpreter import topblkinterpreter
import icelib.frontend.optlang.locus.optimizer as optimizer
import loredb as loredb

argparser = argparse.ArgumentParser(add_help=False)
argparser.add_argument('--loredb_save',
                        required=False, default=False, action='store_true',
                       help="Save the variants result on the DB.")

argparser.add_argument('--loredb_user',
                        required=False, default=None, 
                       help="User for the DB.")

argparser.add_argument('--loredb_ip',
                        required=False, default=None, 
                       help="Ip address for the DB's machine.")

argparser.add_argument('--loredb_pass',
                        required=False, default=None, 
                       help="Password  for the DB.")

argparser.add_argument('--loredb_bench',
                        required=False, default=None, 
                       help="Info about the benchmark to saved on DB's machine (6 infos separated by colon).")

logice = logging.getLogger(__name__)

class OpenTunerToolLoredb(AbstractSearchTool, MeasurementInterface):
    """ Opentuner driver to search optimization space """

    __INTERCHANGE_NAME = "RoseLore.Interchange"
    __DIST_NAME = "RoseLoreRef.Distribute"
    __TILING_NAME = "RoseLore.Tiling"
    __UNAJ_NAME = "RoseLore.UnrollAndJam"
    __UNROLL_NAME = "RoseLoreRef.Unroll"

    def __init__(self, iceargs): 
        self.optool = OpenTunerTool(iceargs)
        self.finalresult = self.optool.finalresult
        AbstractSearchTool.__init__(self, "OpenTunerLoreDb")

        logice.info("Number of tests: %d",self.optool.iceargs.ntests)

        MeasurementInterface.__init__(self, self.optool.otargs)

        iceargsobj = self.optool.iceargs

        self.ldb_lid = None
        if iceargsobj.loredb_save:
            if iceargsobj.loredb_bench is None:
                raise ValueError("loredb_bench is missing!")
            else:
                ldb_bench_list = iceargsobj.loredb_bench.split(':')
                if len(ldb_bench_list) != 6:
                    raise ValueError("Expecting 6 values separated by colon. Received {} .".format(iceargsobj.loredb_bench))
                #endif
           #endif
            args = (iceargsobj.loredb_ip, iceargsobj.loredb_user, \
                    iceargsobj.loredb_pass, "locus") 
            logice.info("Creating the connection... {} {}".format(args, iceargsobj.loredb_bench))
            loredb.connect(args)

            #Save loop infor in the DB.
            #ldb_bench_list[5] = int(ldb_bench_list[5])
            self.ldb_lid = loredb.insert_loop(*ldb_bench_list)
            loredb.commit()
            logice.info("Saved loopid= {}".format(self.ldb_lid))
        #endif
    #enddef

    def convertOptUni(self, inpoptuni, parsedsrcfiles, orighashes):
        optuni = copy.deepcopy(inpoptuni)
        self.queryOpt(optuni, parsedsrcfiles, self.optool.iceargs)
        ret = self.optool.convertOptUni(optuni, parsedsrcfiles, orighashes)
        return ret

    def manipulator(self):
        return self.optool.manipulator()

    def search(self, origmetric=None):
        srch_start = time.time()

        searchobj = self.optool.optuni.search

        # Run the oringinal with all the compiler modes.
        if searchobj.buildorig is not None:
            buildcmd = searchobj.buildorig
        else:
            buildcmd = searchobj.buildcmd
        #endif

        if searchobj.runorig is not None:
            runcmd = searchobj.runorig
        else:
            runcmd = searchobj.runcmd
        #endif

        medianccmet = OpenTunerToolLoredb.runCCmodesLore(buildcmd,
                runcmd, self.optool.iceargs.output,
                self.optool.iceargs.tfunc, self.call_program, self.optool.timing)

        origmetric = medianccmet["avx2_median"]

        if self.optool.iceargs.loredb_save:
            OpenTunerToolLoredb.saveInLoreDB(medianccmet, self.ldb_lid, {}, [])
        #endif

        ret = OpenTunerTool.search_construct(self, self.optool, origmetric)

        # Closing connection to the db
        if self.optool.iceargs.loredb_save:
            loredb.disconnect()
            logice.info("Closed the db connection.")
        #endif

        srch_end = time.time()
        self.optool.timing[OpenTunerTool.TIME_SRCH].append(srch_end - srch_start)

        OpenTunerTool.printTimingReport(self.optool.timing)

        return ret
    #enddef

    def save_final_config(self, configuration):
        self.optool.save_final_config(configuration)
        self.finalresult = self.optool.finalresult
    #enddef

    def compile_and_run(self, desired_result, input, limit):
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
            logice.warning(e)
            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))
        #endtry

        searchobj = self.optool.optuni.search

        try:
            logice.debug("cfgint:\n{}".format(cfgint))

            #self.convertdebug.write("### Cfg {}.\n".format(cfg_id))
            self.optool.convertDesiredResult(cfgint)

            ###
            # Evaluate the global scope.
            # before interpreting global scope need to add the global scope
            # search variables need to be added to global scope.
            topblkinterpreter(self.optool.optuni.topblk)

            ###
            # Evaluate the search def block statements that may depend on the
            # global scope.
            localbuildcmd = searchobj.execute(searchobj.buildcmd)
            localruncmd = searchobj.execute(searchobj.runcmd)
            localcheckcmd = searchobj.execute(searchobj.checkcmd)
            #endfor

            #self.convertdebug.write("%%% End Cfg {}.\n".format(cfg_id))
            gencode_start = time.time()
            undoList = CodeGen.genCode(self.optool.parsedsrcfiles, 
                    self.optool.orighashes, self.optool.optuni, 
                    self.optool.iceargs, cfg_id)

            gencode_end = time.time()
            self.optool.timing[OpenTunerTool.TIME_GEN].append(gencode_end - gencode_start)

        except OptimizationError as e:
            return Result(state='ERROR',time=float('inf'))

        except Exception as e:
            # Code generation failed, go to next!
            logice.exception(e)
            #logice.error(e)

            # Fixed What to return to OpenTuner when experiment fail?
            return Result(state='ERROR',time=float('inf'))

        else:
            dbmutationdict = {}
            dbmutationlist = []
            if self.optool.iceargs.loredb_save:
                # Info about the transformations to be save on the Database.
                dbmutationdict, dbmutationlist = OpenTunerToolLoredb.getTransfInfo(self.optool.optuni)
                logice.info("dbmutationdict: {}".format(dbmutationdict))
                logice.info("dbmutationlist: {}".format(dbmutationlist))
            #endif

        finally:
            # Revert the AST to the original
            self.optool._revert2origsearchnodes()
            logice.debug("Returned the optuni to original state.")
        #end try

        # Run all the compiler mode for the current variants.
        medianccmet = OpenTunerToolLoredb.runCCmodesLore(searchobj.buildcmd,
                searchobj.runcmd, self.optool.iceargs.output,
                self.optool.iceargs.tfunc, self.call_program, self.optool.timing)

        metric = medianccmet["avx2_median"]

        chccmd_start = time.time()

        # Check result before adding to the database.
        ckretcodedict = OpenTunerToolLoredb.checkVariantResult(searchobj.checkcmd, self.call_program)

        chccmd_end = time.time()
        self.optool.timing[OpenTunerTool.TIME_CHK].append(chccmd_end - chccmd_start)

        if ckretcodedict and "avx2_median" in ckretcodedict:
            ckretcode = ckretcodedict["avx2_median"]
        else:
            ckretcode = None
        #endif

        anyerror = False
        for valret in ckretcodedict.itervalues():
            if valret != 0:
                anyerror = True
                break
        #endif

        if self.optool.iceargs.loredb_save and not anyerror:
            OpenTunerToolLoredb.saveInLoreDB(medianccmet, self.ldb_lid, dbmutationdict, dbmutationlist)
        else:
            logice.warning("Because of unmatching results from the checkcmd the metrics were not saved to the database.")
        #endif

        self.optool.cfgsexecuted = OpenTunerTool.variantEpilog(undoList, 
                self.optool.iceargs.output, metric,
                self.optool.origmetric, cfg_id, ckretcode, cfg,
                self.optool.cfgsexecuted, self.optool._prettyprintcfg)

        return Result(time=metric)
    #end def

    @staticmethod
    def blahprintTimingReport(timedict):
        logice.info("Time Report:")
        for key, val in timedict.iteritems():
            _sum = sum(val)
            _max = max(val)
            _min = min(val)
            _mean = _sum / len(val)
            _var = sum((xi - _mean) ** 2 for xi in val) / len(val)
            _stdev = math.sqrt(_var)
            logice.info("{} (seconds) = sum: {:.3f} max: {:.3f} min: {:.3f} mean: {:.3f} var: {:.3f} stddev: {:.3f}".format(key,
                _sum, _max, _min, _mean, _var, _stdev))
        #endfor
    #enddef

    @staticmethod
    def runCCmodesLore(buildcmd, runcmd, argoutput, tfunc, call_fn, timedict):
        ccmetrics = {}
        for ccmode in ["sse","avx","avx2","novec","o3","base"]:
            #expects command to be a locusast.Constant
            revbuildcmd = buildcmd.value.replace('CCMODE',ccmode)

            bldcmd_start = time.time()
            OpenTunerTool.buildVariant(revbuildcmd, argoutput, call_fn)

            bldcmd_end = time.time()
            timedict[OpenTunerTool.TIME_BLD].append(bldcmd_end - bldcmd_start)

            #expects command to be a locusast.Constant
            revruncmd = runcmd.value.replace('CCMODE',ccmode)

            runcmd_start = time.time()
            metric,_ = OpenTunerTool.assessVariant(revruncmd, argoutput,
                tfunc, call_fn)

            runcmd_end = time.time()
            timedict[OpenTunerTool.TIME_RUN].append(runcmd_end - runcmd_start)

            ccmetrics[ccmode] = metric
        #endfor

        medianccmet = {key+"_median": val for key, val in ccmetrics.iteritems()}
        logice.info("median ccmetrics {}".format(medianccmet))

        return medianccmet
    #enddef

    @staticmethod
    def saveInLoreDB(medianccmet, ldb_lid, dbmutationdict, dbmutationlist):
        compinfo = ("icc", "17.0.1")
        machinfo = "E5-1630"
        logice.info("Saving metrics at the DB... ")
        if ldb_lid is not None:
            mid = loredb.insert_mutation(ldb_lid, dbmutationdict, dbmutationlist)
            loredb.insert_execution(ldb_lid, mid, compinfo, machinfo, medianccmet)
            loredb.commit()
            #####loredb.insert_execution(lid, mid,  ("icc", "17.0.1"), "E5-1630", {'vec_median' : metric } )
            logice.info("   DB loopid= {} mutid= {}".format(ldb_lid, mid))
        else:
            logice.error("Problem on loop insertion in the database!")
        #endif
    #enddef

    @staticmethod
    def checkVariantResult(checkcmd, call_fn):
        ckretcodedict = {}
        if checkcmd is not None:
            for ccmode in ["sse","avx","avx2","novec","o3","base"]:
                #expects command to be a locusast.Constant
                revckcmd = checkcmd.value.replace('CCMODE',ccmode)
                runck = call_fn(revckcmd)
                maxl = 1500
                ckstdout = runck['stdout']
                ckstderr = runck['stderr']
                ckretcode = runck['returncode']
                logice.info("Checking {} retcode: {} {} stderr: {} stdout: {}".format(
                    ccmode, ckretcode, revckcmd,
                    ckstdout[:maxl] + ".." if len(ckstdout) > maxl else ckstdout,
                    ckstderr[:maxl] + ".." if len(ckstderr) > maxl else ckstderr))
                ckretcodedict[ccmode+"_median"] = ckretcode
            #endfor
        #endif
        return ckretcodedict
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

    @staticmethod
    def getTransfInfo(optuni):
        dbmutationdict = {}
        dbmutationlist = []
        # Get all the optimizations executed
        #for ent in self.optool.optuni.entities():
        for ent in optuni.entities():
            visID = GenericVisitorWScope(FuncCall)
            visID.visit(ent)

            for pa_func, func, funcscope in visID.values:
                logice.info("Ent: {} Func name: {}".format(ent.id, func.name))

                for arg in func.arglist:
                    logice.debug("    Args: {} type: {}".format(arg, type(arg)))

                func_name_str = str(func.name)

                if func_name_str == OpenTunerToolLoredb.__INTERCHANGE_NAME:
                    arg = next(iter(func.arglist)) # Assuming 1 arg
                    depth_value="None"
                    depth_value = optimizer.findScopeIdPerm(ID("depth"), funcscope)

                    if arg.expr is not None:
                        #get depth value from permorder variable
                        order = optimizer.findScopeIdPerm(arg.expr, funcscope)
                    #endif

                    #Calc the lexicographic order
                    lexorder = OpenTunerToolLoredb.getLexicoRank(order)
                    dbmutationlist.append("interchange")
                    dbmutationdict['interchange'] = "depth="+str(depth_value)+",order="+str(lexorder)

                elif func_name_str == OpenTunerToolLoredb.__TILING_NAME or\
                        func_name_str == OpenTunerToolLoredb.__UNAJ_NAME:
                    iter_arg = iter(func.arglist)
                    arg = next(iter_arg) # Assuming 1 arg
                    level="None"
                    if arg.id is not None and\
                        str(arg.id) == "loop" and\
                        arg.expr is not None:
                        level = optimizer.findScopeIdPerm(arg.expr, funcscope)
                    #endif

                    arg = next(iter_arg) # Assuming 2 arg
                    factor="None"
                    if arg.id is not None and\
                        str(arg.id) == "factor" and\
                        arg.expr is not None:
                        factor = optimizer.findScopeIdPerm(arg.expr, funcscope)
                    #endif

                    if func_name_str == OpenTunerToolLoredb.__TILING_NAME:
                        optname = 'tiling'
                    elif func_name_str == OpenTunerToolLoredb.__UNAJ_NAME:
                        optname = 'unrolljam'
                    #endif

                    #logice.info("level|indexUAJ={} size|T1fac={}".format(level, factor))
                    dbmutationlist.append(optname)
                    dbmutationdict[optname] = "level="+str(level)+",size="+str(factor)

                elif func_name_str == OpenTunerToolLoredb.__UNROLL_NAME:
                    factor="None"
                    for arg in func.arglist:
                        if arg.id is not None and\
                            str(arg.id) == "factor" and\
                            arg.expr is not None:
                            factor = optimizer.findScopeIdPerm(arg.expr, funcscope)
                            break
                        #endif
                    #endfor

                    #logice.info("size|UNfac={}".format(factor))
                    optname = 'unrolling'
                    dbmutationlist.append(optname)
                    dbmutationdict[optname] = str(factor)

                elif func_name_str == OpenTunerToolLoredb.__DIST_NAME:
                    #get depAvail  var
                    allow_dep = optimizer.findScopeIdPerm(ID("depAvail"), funcscope)
                    str_allow_dep = "1" if allow_dep else "0"
                    optname = "distribution"
                    dbmutationlist.append(optname)
                    dbmutationdict[optname] = "allow_dep="+str_allow_dep
                    #logice.info("depAvail={}".format(allow_dep))

                elif "Query." in str(func_name_str):
                    logice.debug("Query function {} ignored!".format(func_name_str))

                else:
                    raise RuntimeError("Found an FuncCall {} not recognized.".format(func_name_str))
                #endif
            #endfor
        #endfor
        return dbmutationdict,dbmutationlist
    #enddef

    @staticmethod
    def getLexicoRank(vecorder):
        vecorderval = [int(val.value) 
                if val.type == int else TypeError("Expecting int and got {} .".format(val.type)) 
                for val in vecorder]
        pos = len(vecorder)
        origvec = list(range(pos))
        # if the vec is in ascendent order return 0 (Which means no interchange)
        if origvec == vecorderval:
            return 0
        #endif
        final_pos = 0
        for val_int in vecorderval:
            minv = pos-1 if pos-1 < val_int else val_int
            final_pos += minv * OpenTunerToolLoredb.myfactorial(pos-1)
            pos -= 1
        #endfor
        return final_pos
    #enddef

    @staticmethod
    def myfactorial(n):
        result = 1
        for i in range(2,n+1):
            result *= i
        #endfor
        return result
    #endif

