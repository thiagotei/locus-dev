'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.util.exceptions import OptExecError, NotLegalOptimizationError
from icelib.backend.gencache import GenCache

log = logging.getLogger("callmethodfftw")

class CallMethodFftw(AbstractOptTool):

    def __init__(self):
        pass

    class BaseFftw(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'id': str, 'nextid' : str, 'buffer': str }

        @staticmethod
        def getSearchParams():
            return {}

        @staticmethod
        def getSearchTypes():
            return {}

        @classmethod
        def getToolName(cls):
            return "CallMethodFftw"

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            try:
                buffername = params.get('buffer')
                curid = params.get('idarg')
                nextid = params.get('nextid')
                #beginv = params.get('begin')
                #endv = params.get('end')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #print("BaseFftw curid:"+str(curid) + " nextid:"+str(nextid))
                line = cls.createstr(curid, nextid);
                buf.write(line)

            return srccode
        #enddef

        @classmethod
        def createstr(cls, curid, nextid):
            #print "createstr", curid, nextid, type(curid), type(nextid), cls._CODESTR
            return cls._CODESTR.format(str(curid), str(nextid))
        #enddef
    #endclass

    class Iterative(BaseFftw):
#        _CODESTR = r"""solver *s{0} = NULL;
#if(!s{0}){{fprintf(stderr, "Solver s{0} not found!\n"); exit(1);}}
#plan *cld{0} = s{0}->adt->mkplan(s{0}, pbl{0}, ego);
#if(!cld{0}){{fprintf(stderr, "CLD mkplan failed!\n"); exit(1);}}
#"""

        @classmethod
        def apply(cls, srccode, orighashes, params, regiongoalname, args, combid, optid):
            std = ""
            error = "CallMethodFftw.Iterative not implemented, it "\
                    "have would've resulted in slowdonw anyway!!!!"
            retcode = 1
            raise NotLegalOptimizationError("Optimization not implemented!",std,error,retcode)
    #endclass

    # Creates the plan, 1st to be called.
    class ProlApiplan(BaseFftw):
        _CODESTR = r"""pldesc[flagidx] = "LOCUS";
int howmany = 1, rank = 1, istride = 1, idist = 1, ostride = 1, odist = 1;
const int *inembed = 0;
const int *onembed = 0;

R *ri, *ii, *ro, *io;
if (!fftw_many_kosherp(rank, &n, howmany)){{printf("Eita something weird!\n");exit(1);}}

EXTRACT_REIM(FFTW_FORWARD, in, &ri, &ii);
EXTRACT_REIM(FFTW_FORWARD, out, &ro, &io);

tensor *sz = fftw_mktensor_rowmajor(rank, &n, N0(inembed), N0(onembed), 2 * istride, 2 * ostride);
tensor *vecsz = fftw_mktensor_1d(howmany, 2 * idist, 2 * odist);
problem * pbl{1} = fftw_mkproblem_dft_d(sz, vecsz,
                                    TAINT_UNALIGNED(ri, flags),
                                    TAINT_UNALIGNED(ii, flags),
                                    TAINT_UNALIGNED(ro, flags),
                                    TAINT_UNALIGNED(io, flags));

planner *ego = fftw_mkapiplan_locus_prol(flags, pbl{1});
if(!ego){{fprintf(stderr, "Error creating planner!\n");exit(1);}};
"""
    #endclass

    # Finalizes plan creation. Last to be called.
    class EpilApiplan(BaseFftw):
        _CODESTR = r"""fftw_plan theplan = fftw_mkapiplan_locus_epil(sign, ego, cld{1}, pbl{1});
"""
    #endclass

    # Creates a VT plan
    class ProlVT(BaseFftw):
        _CODESTR = r"""solver *s{0} = fftw_findSolver(ego, "fftw_dft_vrank_geq1_register", 0);
if(!s{0}) {{fprintf(stderr, "Solver s{0} not found!\n");exit(1);}}
vrankinfo *inf{1} = fftw_mkplan_vrankgeq1_prol(s{0}, pbl{0}, ego);
const problem * pbl{1} = inf{1}->cld_prb;
"""
    #endclass

    # Finalizes the creation a VT plan
    class EpilVT(BaseFftw):
        _CODESTR = r"""plan *cld{0} = fftw_mkplan_vrankgeq1_epil(s{0}, cld{1}, inf{1});
fftw_destroy_vrank_info(inf{1});
"""
    #endclass

    # Creates a CT plan.
    class ProlDftCt(BaseFftw):
        _CODESTR = r"""/* ProlDftCt code here {0} */"""
#        _CODESTR = r"""ctditinfo *inf{1} = fftw_mkplan_ctdit_prol(sW{0}, pbl{0}, ego);
#const problem *pbl{1} = (const problem *) inf{1}->cld_prb;
#if(!inf{1}) {{fprintf(stderr, "CT inf is not applicable.\n" ); exit(1);}}
#plan *cldw{0} = ((const ct_solver *) sW{0})->mkcldw((const ct_solver*)sW{0},
#           inf{1}->r, inf{1}->m * inf{1}->d[0].os, inf{1}->m * inf{1}->d[0].os,
#           inf{1}->m, inf{1}->d[0].os,
#           inf{1}->v, inf{1}->ovs, inf{1}->ovs,
#           0, inf{1}->m,
#           inf{1}->p->ro, inf{1}->p->io, ego);
#if(!cldw{0}) {{fprintf(stderr, "No cldw{0} plan!\n"); exit(1);}}
#"""
    #endclass

    # Finish the creation of a CT plan.
    class EpilDftCt(BaseFftw):
        _CODESTR = r"""plan *cld{0} = fftw_mkplan_ctdit_epil(sW{0}, cldw{0}, cld{1}, inf{1});
if(!cld{0}) {{fprintf(stderr, "CT {0} plan is null!\n"); exit(1);}}
fftw_destroy_ctdit_info(inf{1});
"""
    #endclass

    # Just the indirect before solver.
    class ProlIndirect(BaseFftw):
        _CODESTR = r"""solver *sindir{0} = fftw_findSolver(ego,"fftw_dft_indirect_register", 0);
if(!sindir{0}) {fprintf(stderr, "Solver sindir{0} not found!"); exit(1);}
indinfo *iinf{1} = fftw_alloc_indir_info();
if(!iinf{1}) {fprintf(stderr, "indirect {1} solver not applicable!\n"); exit(1);}
const problem *pbl{1} = (const problem *) iinf{1}->cldcpy_prb;
"""

    class MiddleIndirect(BaseFftw):
        _CODESTR = r"""plan *tmpcldcpy{0} = cld{1};
const problem *pbl{1} = (const problem *) iinf{1}->cld_prb;
"""
    #endclass

    class EpilIndirect(BaseFftw):
        _CODESTR = r"""plan cld{0} = fftw_mkplan_indir_epil(sindir{0}, tmpcldcpy{0}, cld{1});
if(!cld{0}){fprintf(stderr, "Indirect {0} plan is null!\n"); exit(1);}
fftw_destroy_indir_info(iinf{1});
"""

    # Codelets base class for codelets (T for dftw, N for dft)
    class BaseCodelets(BaseFftw):
        _CODELET_SUFIX = "_avx"
        #_CODESTR = """solver {4}{0} = fftw_findSolver(\"{2}{3}\", 0);
#if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found"); exit(1);}}
#"""
        @classmethod
        def createstr(cls, curid, nextid):
            return cls._CODESTR.format(str(curid), str(nextid),
                    cls._CODELET_NAME, cls._CODELET_SUFIX, cls._SOLVER_VAR)
        #enddef
    #endclass

    class BaseCldCodelets(BaseCodelets):
        _SOLVER_VAR = "s"
        _CODESTR = r"""solver *{4}{0} = fftw_findSolver(ego, "{2}{3}", 0);
if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found!\n"); exit(1);}}
plan *cld{0} = s{0}->adt->mkplan({4}{0}, pbl{0}, ego);
if(!cld{0}){{fprintf(stderr, "CLD cld{0} mkplan failed!\n"); exit(1);}}
"""
#        @classmethod
#        def createstr(cls, curid, nextid):
#            return cls._CODESTR.format(str(curid), str(nextid),
#                    cls._CODELET_NAME, cls._CODELET_SUFIX, cls._SOLVER_VAR)
#        #enddef
    #endclass

    class BaseCldwCodelets(BaseCodelets):
        _SOLVER_VAR = "sW"
        _CODESTR = r"""solver *{4}{0} = fftw_findSolver(ego, "{2}{3}", 0);
if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found!\n"); exit(1);}}
ctditinfo *inf{1} = fftw_mkplan_ctdit_prol(sW{0}, pbl{0}, ego);
if(!inf{1}) {{fprintf(stderr, "CT inf {1} is not applicable.\n" ); exit(1);}}
const problem *pbl{1} = (const problem *) inf{1}->cld_prb;
plan *cldw{0} = ((const ct_solver *) {4}{0})->mkcldw((const ct_solver*) {4}{0},
           inf{1}->r, inf{1}->m * inf{1}->d[0].os, inf{1}->m * inf{1}->d[0].os,
           inf{1}->m, inf{1}->d[0].os,
           inf{1}->v, inf{1}->ovs, inf{1}->ovs,
           0, inf{1}->m,
           inf{1}->p->ro, inf{1}->p->io, ego);
if(!cldw{0}) {{fprintf(stderr, "No cldw{0} plan!\n"); exit(1);}}
"""
    #endclass

    # Dftw-genericbuf only showed up on fft length >= 512K elements.
    # there are 7x5 dftw-genericbuf kernels. look at dftw-genericbuf source.
    class ProlWGenBuf(BaseCldwCodelets):
        _CODELET_SUFIX = ""
        _CODELET_NAME  = "fftw_ct_generic_register"
        _SOLVER_VAR = "sGenW"
        _CODESTR = r"""solver *{4}{0} = fftw_findSolver(ego, "{2}{3}", 0);
if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found!\n"); exit(1);}}
ctditinfo *inf{1} = fftw_mkplan_ctdit_prol({4}{0}, pbl{0}, ego);
if(!inf{1}) {{fprintf(stderr, "CT inf{1} is not applicable.\n" ); exit(1);}}
const problem *pbl{1} = (const problem *) inf{1}->cld_prb;
wgenbufinfo *infgb{0} = fftw_mkcldw_wgenbuf_prol((const ct_solver*){4}{0},
           inf{1}->r, inf{1}->m * inf{1}->d[0].os, inf{1}->m * inf{1}->d[0].os,
           inf{1}->m, inf{1}->d[0].os,
           inf{1}->v, inf{1}->ovs, inf{1}->ovs,
           0, inf{1}->m,
           inf{1}->p->ro, inf{1}->p->io, ego);
if(!infgb{0}) {{fprintf(stderr, "No infgb{0} plan!\n"); exit(1);}}
"""
    #endclass

    class EpilWGenBuf(BaseCldwCodelets):
        _CODELET_SUFIX = ""
        _CODELET_NAME  = "fftw_ct_generic_register"
        _SOLVER_VAR = "sGenW"
        _CODESTR = r"""plan *cldw{0} = fftw_mkcldw_wgenbuf_epil((const ct_solver *) sW{0}, cld{1}, infgb{0});
if(!cldw{0}) {fprintf(stderr, "dftw-genericbuf {0} plan is null!\n"); exit(1);}
fftw_destroy_wgenbuf_info(infgb{0});
"""
    #endclass

    # T Codelets
    class T1fv_2(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_2"

    class T2fv_2(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_2"

    class T1fv_4(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_4"

    class T2fv_4(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_4"

    class T3fv_4(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t3fv_4"

    class T1fv_8(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_8"

    class T2fv_8(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_8"

    class T3fv_8(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t3fv_8"

    class T1fv_16(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_16"

    class T2fv_16(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_16"

    class T3fv_16(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t3fv_16"

    class T1fv_32(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_32"

    class T2fv_32(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_32"

    class T3fv_32(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t3fv_32" #+BaseCodelets._CODELET_SUFIX;

    class T1fv_64(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t1fv_64"

    class T2fv_64(BaseCldwCodelets):
        _CODELET_NAME = "fftw_codelet_t2fv_64"

    # N Codelets
    class N1fv_2(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_2"

    class N2fv_2(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_2"

    class N1fv_4(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_4"

    class N2fv_4(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_4"

    class N1fv_8(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_8"

    class N2fv_8(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_8"

    class N1fv_16(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_16"

    class N2fv_16(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_16"

    class N1fv_32(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_32"

    class N2fv_32(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_32"

    class N1fv_64(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_64" #+_CODELET_SUFIX;

    class N2fv_64(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n2fv_64"

    class N1fv_128(BaseCldCodelets):
        _CODELET_NAME = "fftw_codelet_n1fv_128"

