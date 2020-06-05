'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, socket
#import ..resultsdb.connect as rdb
from ..resultsdb.connect import connect
#import ..resultsdb.models as dbm
from ..resultsdb.models import Experiment, Search, Variant
from datetime import datetime
from icelib.util.cmds import Commands

log = logging.getLogger(__name__) 

class LocusDBResultHandler(object):

    def __init__(self, ctx=None, **kwargs):
        self.ctx = ctx
        log.info(f"Connecting to database {self.ctx.iceargs.database}...")
        self.engine, self.session = connect(self.ctx.iceargs.database)
        log.info("Session started!")
        log.info(f"kwargs: {kwargs}")
        self.searchdb = Search(hostname=socket.gethostname(),
                                    locusfilename=kwargs['locusfilename'],
                                    searchtool=kwargs['searchtool'],
                                    searchtech=kwargs['searchtech'],
                                    started_at=datetime.now())

    def __enter__(self):
        return self

    def __exit__(self, type, value, traceback):
        self.searchdb.finished_at = datetime.now()
        self.session.commit()
        self.session.close()

    def run(self, cfg,
            bldres, evalres, chkres, 
            metric, prettyprintcfg_fn, starttime, **kwargs):

        # Time is seconds passed relatively to the search process start.
        elapsed = (datetime.now() - starttime).total_seconds()

        log.info("ElapsedSearch: {:7.1f} (sec) Variant result cfgid := {} cfgexec := {} check := {} time := {} speedup := {} cc := {} cfg := {} ".format(elapsed, 
            "{:5d}".format(self.ctx.lastcfgid),
            "{:5d}".format(self.ctx.cfgsexecuted),
            None if chkres is None else chkres['returncode'],
            "{:7.2f}".format(metric),
            None if self.ctx.origmetric is None else "{:7.2f}".format(self.ctx.origmetric/metric),
            "X", prettyprintcfg_fn(self.ctx.searchnodes, cfg)))

        ## Save in database
        newvar = Variant(timestamp=datetime.now(),
                cfgid=self.ctx.lastcfgid,
                search=self.searchdb)

        exps = []
        #
        # If the experiment had multiple runs and they are provided, 
        # add them to the database.
        # Otherwise just the chosen metric (e.g., median).
        #
        if 'metricinfo' in kwargs and 'evals' in kwargs['metricinfo']:
            log.info(f"metricinfo: {kwargs}")
            metric_kwargs = kwargs['metricinfo']
            search_metric = metric_kwargs['metric']
            for v in kwargs['metricinfo']['evals']:
                newexp=Experiment(metric=v, variant=newvar)
                exps.append(newexp)
            ##
        else:
            newexp=Experiment(metric=metric, variant=newvar)
            exps.append(newexp)
        #
        #self.session.add(newexp)
        self.session.add_all(exps)
        self.session.commit()
        #
    #enddef
#endclass


