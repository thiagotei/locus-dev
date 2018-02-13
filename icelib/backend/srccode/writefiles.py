'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from annotparser import AnnotParser

log = logging.getLogger('WriteSrcFile')

class WriteSrcFile(object):
    """Write a src file to be optimized """

    def __init__(self):
        pass

    @staticmethod
    def writesrccode(srcfilename, srccode): 

        with open(srcfilename, 'w') as f:
            for coreg in srccode:
                buf = coreg.getCodeString()
                f.write(buf)

