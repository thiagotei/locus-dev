'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:smarttab:autoindent:

import logging

log = logging.getLogger("Interpreter")

def interpreter(optspace):
    optspace.execute(optspace.scope)
