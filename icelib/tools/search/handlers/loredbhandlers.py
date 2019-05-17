'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging

from icelib.util.cmds import Commands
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

log = logging.getLogger(__name__)

class LoredbHandler(DefaultHandler):
    INFO = ""
    cclist = ["sse","avx","avx2","novec","o3","base"]

    def __init__(self):
        pass

    @classmethod
    def run(cls, cmd, timeout=None, limstd=600, limerr=600, _raise_=True):
        ccret = {}
        for ccmode in cls.cclist:
            revcmd = cmd.replace('CCMODE',ccmode)
            ccret[ccmode] = super(LoredbHandler, self).run(revcmd, timeout, limstd, limerr, _raise_)
        return ccret
    #enddef
#endclass

class LoredbPrebuildHandler(LoredbHandler):
    INFO = "LoredbPrebuild"

class LoredbBuildHandler(LoredbHandler):
    INFO = "LoredbBuild"

class LoredbEvalHandler(LoredbHandler):
    INFO = "LoredbEval"

class LoredbCheckHandler(LoredbHandler):
    INFO = "LoredbCheck" 

class LoredbResultHandler(object):

    def __init__(self):
        pass

    def __enter__(self):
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
        return self
    #enddef

    def __exit__(self, type, value, traceback):
        # Closing connection to the db
        if self.optool.iceargs.loredb_save:
            loredb.disconnect()
            logice.info("Closed the db connection.")
        #endif
    #enddef

    def run(self, ctx, cfg,
            bldres, evalres, chkres, 
            metric, prettyprintcfg_fn):
        dbmutationdict = {}
        dbmutationlist = []
        if self.optool.iceargs.loredb_save:
            # Info about the transformations to be save on the Database.
            dbmutationdict, dbmutationlist = OpenTunerToolLoredb.getTransfInfo(self.optool.optuni)
            log.info("dbmutationdict: {}".format(dbmutationdict))
            log.info("dbmutationlist: {}".format(dbmutationlist))
        #endif

        if self.optool.iceargs.loredb_save and not anyerror:
            LoredbResultHandler.saveInLoreDB(medianccmet, self.ldb_lid, dbmutationdict, dbmutationlist)
        else:
            log.warn("Because of unmatching results from the checkcmd the metrics were not saved to the database.")
        #endif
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
            log.info("   DB loopid= {} mutid= {}".format(ldb_lid, mid))
        else:
            log.error("Problem on loop insertion in the database!")
        #endif
    #enddef
#endclass

