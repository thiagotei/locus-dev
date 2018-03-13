'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, os
import string

from icelib.util.constants import stringCodeType, ICE_OUTPUT_MODE_STDOUT,\
ICE_OUTPUT_MODE_INPLACE, ICE_OUTPUT_MODE_SUFFIX

log = logging.getLogger('Writer')

class Writer(object):
    """Write a src file to be optimized """

    BACKUP_SUFFIX = '.bkp'

    def __init__(self):
        pass

    @staticmethod
    def writesrccode(srccode, args):

        if args.output == 'stdout':
            Writer.writer(sys.stdout.write, srccode)

        else:
            outputname = "undefined"
            undoBackup = None

            if args.output == ICE_OUTPUT_MODE_SUFFIX:
                brokenstr = string.rsplit(srccode.srcfilename, '.', 1)
                if len(brokenstr) == 2:
                    outputname = brokenstr[0] + args.suffix + "." + brokenstr[1]
                else:
                    outputname = srccode.srcfilename + args.suffix

            elif args.output == ICE_OUTPUT_MODE_INPLACE:
                bkpname = srccode.srcfilename+Writer.BACKUP_SUFFIX
                os.rename(srccode.srcfilename, bkpname)
                outputname = srccode.srcfilename
                # Only used if output mode is inplace that needs to undo file
                # to original version.
                undoBackup = (srccode.srcfilename, bkpname)

            with open(outputname, 'w') as f:
                Writer.writer(f.write, srccode)

            return undoBackup

    @staticmethod
    def writetmpsrccode(srccode, outputname):
        with open(outputname, 'w') as f:
            Writer.writer(f.write, srccode)

    @staticmethod
    def writer(writefunc, srccode):
        log.debug("{} is of filetype {}.".format(srccode.srcfilename,\
            stringCodeType(srccode.filetype)))
        for coreg in srccode:
            buf = coreg.getCodeString(srccode.filetype)
            writefunc(buf)

