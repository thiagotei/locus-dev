'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging, sys, os.path

try:
    from lark import Lark, inline_args, Transformer
    from lark.tree import pydot__tree_to_png
except ImportError as e:
    print "You need to install lark-parser (I've used pip for it)!"
    print "You should install apt-get install graphviz and "
    print "pip install --user pydot to use pydot__tree_to_png ."
    raise

import icelib.frontend.optlang.locus.locusast as locusast
from icelib.frontend.optlang.optlanginterface import AbstractOptLang
from icelib.util.misc import getDynClass, getOptClass, getToolClass

log = logging.getLogger("LocusParser")

class LocusParser(AbstractOptLang):
    __grammarfile = 'locus.g'

    def __init__(self, optfilename):
        log.info("Start")
        try:
            path = os.path.abspath(__file__)
            dir_path = os.path.dirname(path)
            absgrammarfile = os.path.join(dir_path, LocusParser.__grammarfile)
            print absgrammarfile
            with open(absgrammarfile, 'r') as f:
                locusparser = Lark(f, parser='lalr', start="start")
        except Exception as e:
            raise

        if optfilename:
            try:
                with open(optfilename, 'r') as f:
                    optfilebuf = f.read()

            except IOError as e:
                log.error("Optimization file %s not found.", optfilename)
                return
            except Exception as e:
                raise
            else:
                tree = locusparser.parse(optfilebuf)
                pydot__tree_to_png(tree, "./locusgrammar.png")
                print tree.pretty()
                locustransformer = LocusTreeTransformer()
                locustransformer.transform(tree)

        else:
            log.error("No optimization file provided.", optfilename)
            return


#    def _parse(self, optfilebuf):
#        locusparser = Lark()

    def genOptUni(self):
        pass


class LocusTreeTransformer(Transformer):
    def __init__(self):
        self.ast = locusast.LocusAST()

    def start(self, v):
        log.debug("Start %s",v)
        #print "Start", v
        pass

    def searchdef(self, v):
        print "SearchDef",v
        return locusast.SearchDef(**v[0])

    def search_block(self, v):
        print "search_block", v
        # fuse all dicts
        final = {}
        for d in v:
            final.update(d)
        return final

    def prebuildstmt(self, v):
        log.debug("%s", v[0])
        return {"prebuildcmd":v[0]}

    def measureorigstmt_true(self, v):
        #log.debug("measureorigstmt_true %s", v)
        return {"measureorig":True}

    def measureorigstmt_false(self, v):
        #log.debug("measureorigstmt_true %s", v)
        return {"measureorig":False}

    def buildcmdstmt(self, v):
        log.debug("%s",v)
        return {'buildcmd':v[0]}

    def runcmdstmt(self, v):
        return {'runcmd':v[0]}

    def optseqdef(self, v):
        #print "OptSeqDef", v
        pass

    @inline_args
    def string(self, s):
        print "String ",s[1:-1].replace('\\"', '"')
        return s[1:-1].replace('\\"', '"')

    def number(self, v):
        #print "Number", v[0]
        return v[0]

    def add_expr(self, v):
        #TODO optimized if all numbers do a constant folding.
        #print "add_expr", v
        return locusast.AddExpr(v[0],v[1])

    def DEC_NUMBER(self, v):
        print "DEC_NUMBER", v
        return v[0]

    def assign(self, val):
        #print "assign",  val[0], "=",val[1]
        self.ast.vars[val[0]] = val[1]
        return locusast.AssignStmt(val[0],)

