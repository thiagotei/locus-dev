'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, copy

from icelib.tools.opts.opttoolinterface import AbstractOptTool, AbstractOptToolOpt
from icelib.backend.gencache import GenCache 

log = logging.getLogger("callmethodfftw")

class CallMethodFftw(AbstractOptTool):

    def __init__(self):
        pass

    class BaseFftw(AbstractOptToolOpt):
        @staticmethod
        def getParams():
            return {'curid': str, 'nextid' : str, 'buffer': str }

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
                curid = params.get('curid')
                nextid = params.get('nextid')
                #beginv = params.get('begin')
                #endv = params.get('end')
            except KeyError as e:
                log.error("Could not find the info required. {}".format(e))

            with open(buffername, 'a') as buf:
                #line = cls._CALLSTR + "(" + str(beginv) + "," + str(endv) + "- 1, &inp[0]);\n"
                line = cls.createstr(curid, nextid);
                buf.write(line)

            return srccode
        #enddef

        @classmethod
        def createstr(cls, curid, nextid):
            #print "createstr", curid, nextid, type(curid), type(nextid), cls._CODESTR
            return cls._CODESTR.format(str(curid), str(nextid))
        #enddef


    # Creates the plan, 1st to be called.
    class ProlApiplan(BaseFftw):
        _CODESTR = """int howmany = 1, rank = 1, istride = 1, idist = 1, ostride = 1, odist = 1;
const int *inembed = 0;
const int *onembed = 0;

R *ri, *ii, *ro, *io;
if (!fftw_many_kosherp(rank, &n, howmany)){{printf("Eita something weird!\n");
return 0;}}

EXTRACT_REIM(FFTW_FORWARD, in, &ri, &ii);
EXTRACT_REIM(FFTW_FORWARD, out, &ro, &io);

tensor *sz = fftw_mktensor_rowmajor(rank, &n, N0(inembed), N0(onembed), 2 * istride, 2 * ostride);
tensor *vecsz = fftw_mktensor_1d(howmany, 2 * idist, 2 * odist);
problem * pbl = fftw_mkproblem_dft_d(sz, vecsz,
                                    TAINT_UNALIGNED(ri, flags),
                                    TAINT_UNALIGNED(ii, flags),
                                    TAINT_UNALIGNED(ro, flags),
                                    TAINT_UNALIGNED(io, flags));

planner *ego = fftw_mkapiplan_locus_prol(flags, pbl);
if(!ego){{fprintf("Error creating planner!\n");exit(1);}};
"""

    # Finalizes plan creation. Last to be called.
    class EpilApiplan(BaseFftw):
        _CODESTR = """theplan = fftw_mkapiplan_locus_epil(sign, ego, pln{1}, pbl);
"""

    # Creates a VT plan
    class ProlVT(BaseFftw):
        _CODESTR = """solver * s{0} = fftw_findSolver(ego, "fftw_dft_vrank_geq1_register", 0);
if(!s{0}) {{printf("Solver sv1 not found!\n");exit(1);}}
vrankinfo *inf{1} = fftw_mkplan_vrankgeq1_prol(s{0}, inf{0}->cld_prb, ego);
"""

    # Finalizes the creation a VT plan
    class EpilVT(BaseFftw):
        _CODESTR = """pln{0} = fftw_mkplan_vrankgeq1_epil(sv{0}, pln{1}, inf{1});
fftw_destroy_vrank_info(inf{1});
"""

    # Creates a CT plan.
    class ProlDftCt(BaseFftw):
        _CODESTR = """plan *pln{0} = 0;
ctditinfo *inf{1} = fftw_mkplan_ctdit_prol(sW{1}, inf{0}->cld_prb, ego);
if(!inf{1}) {{fprintf(stderr, "CT inf is not applicable.\n" ); exit(1);}}
plan *cldw{0} = ((const ct_solver *) sW{0})->mkcldw((const ct_solver*)sW{0},
           inf{1}->r, inf{1}->m * inf{1}->d[0].os, inf{1}->m * inf{1}->d[0].os,
           inf{1}->m, inf{1}->d[0].os,
           inf{1}->v, inf{1}->ovs, inf{1}->ovs,
           0, inf{1}->m,
           inf{1}->p->ro, inf{1}->p->io, ego);
if(!cldw{0}) {{printf("No cldw{0} plan!\n");}}
"""

    # Finish the creation of a CT plan.
    class EpilDftCt(BaseFftw):
        _CODESTR = """plan *pln{0} = fftw_mkplan_ctdit_epil(sW{0}, cldw{0}, cld{0}, inf{0});
if(!pln{0}) {{fprintf(stderr, "CT {0} plan is null!\n"); exit(1);}}
fftw_destroy_ctdint_info(inf{1});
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

    class BaseCldCodelets(BaseCodelets):
        _CODESTR = """solver {4}{0} = fftw_findSolver(\"{2}{3}\", 0);
if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found"); exit(1);}}
plan *cld{0} = s{0}->adt->mkplan(s{0}, inf{0}->cld_prb, ego);
if(!cld{0}){{fprintf(stderr, "CLD mkplan failed!\n"); exit(1);}}
"""
#        @classmethod
#        def createstr(cls, curid, nextid):
#            return cls._CODESTR.format(str(curid), str(nextid),
#                    cls._CODELET_NAME, cls._CODELET_SUFIX, cls._SOLVER_VAR)
#        #enddef

    class BaseCldwCodelets(BaseCodelets):
        _CODESTR = """solver {4}{0} = fftw_findSolver(\"{2}{3}\", 0);
if(!{4}{0}){{fprintf(stderr, "Solver {4}{0} not found"); exit(1);}}
"""

    class T3fv_32(BaseCldwCodelets):
        _SOLVER_VAR = "sW"
        _CODELET_NAME = "fftw_codelet_t3fv_32" #+BaseCodelets._CODELET_SUFIX;

    class N1fv_64(BaseCldCodelets):
        _SOLVER_VAR = "s"
        _CODELET_NAME = "fftw_codelet_n1fv_64" #+_CODELET_SUFIX;
