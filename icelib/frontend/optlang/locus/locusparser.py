'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging, sys, os.path

try:
    from lark import Lark, Transformer
    from lark.tree import pydot__tree_to_png
except ImportError as e:
    print "You need to install lark-parser (I've used pip for it)!"
    print "You should install apt-get install graphviz and "
    print "pip install --user pydot to use pydot__tree_to_png ."
    raise

from icelib.frontend.optlang.optlanginterface import AbstractOptLang
from icelib.util.misc import getDynClass, getOptClass, getToolClass

log = logging.getLogger("LocusParser")

class LocusParser(AbstractOptLang):
    __grammarfile = 'locus.g'
    #__grammarfile = 'blah.g'
    #__grammarfile = 'locus-dev.g'

    def __init__(self, optfilename):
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
                LocusTreeTransformer().transform(tree)

        else:
            log.error("No optimization file provided.", optfilename)
            return


#    def _parse(self, optfilebuf):
#        locusparser = Lark()

    def genOptUni(self):
        pass


class LocusTreeTransformer(Transformer):
    def optseqdef(self, s):
        print "OptSeqDef", s[0]

    def string(self, (s,)):
        print "String ",s

