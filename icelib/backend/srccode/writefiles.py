'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import string

log = logging.getLogger('Writer')

class Writer(object):
    """Write a src file to be optimized """

    def __init__(self):
        pass

    @staticmethod
    def writesrccode(srccode, args):

        if args.output == 'stdout':
            for coreg in srccode:
                buf = coreg.getCodeString()
                sys.stdout.write(buf)

        else:
            outputname = "undefined"

            if args.output == 'suffix':
                brokenstr = string.rsplit(srccode.srcfilename, '.', 1)
                if len(brokenstr) == 2:
                    outputname = brokenstr[0] + args.suffix + "." + brokenstr[1]
                else:
                    outputname = srccode.srcfilename + args.suffix

            elif args.output == 'inplace':
                bkpname = srccode.srcfilename+'.bkp'
                os.rename(srccode.srcfilename, bkpname)
                outputname = srccode.srcfilename

            with open(outputname, 'w') as f:
                for coreg in srccode:
                    buf = coreg.getCodeString()
                    f.write(buf)

