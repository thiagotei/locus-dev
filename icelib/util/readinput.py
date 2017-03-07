'''

@author: thiago
'''
import os

from icelib.parsers import annot_parser
from icelib.parsers import imp_annot_parser
from icelib.parsers.transf_parser import TransfParser 
from icelib.util.globals import *
 
class ReadInput:
    
    def __init__(self):
       pass

    # Read and parse the file
    @staticmethod
    def parseSourceFile(srcfile, typefile):
        has_ann = False

        debug("Parsing " + srcfile, name="parseSourceFile", level=1)

        # reading the file
        try:
            f = open(srcfile, 'r')
            srccode = f.read()
            f.close()
        except:
            sys.stderr.write("\x1B[00;31m" + "ERROR: could not open and read the file %s\n" % srcfile)
            sys.exit(1)

        debug("[ReadInput][parseSourceFile] finished reading source file : " + srcfile + " --- ")

         # get annotation
        debug("[ReadInput][parseSourceFile] begin parsing annotations --- ")

        # Parse imperative annotations (i.e. vectorize pragmas, jit begin)
        debug("[ReadInput][parseSourceFile] parsing imperative annotations ---- ")
        code_imp, has_ann = imp_annot_parser.ImpAnnotParser.parser(srccode,
                                       typefile)
        debug("[ReadInput][parseSourceFile] END parsing imperative annotations ---- ")

        debug("code_imp %s " % code_imp)

        # Parse nonimperative annotations (i.e. those on the tunning file)
        debug("[ReadInput][parseSourceFile] parsing nonimperative annotations ---- ")
        code_seq = annot_parser.AnnotParser.parser(code_imp, typefile)
        debug("[ReadInput][parseSourceFile] END parsing nonimperative annotations ---- ")

        debug("len code_seq %d " % len(code_seq))
        #debug("code_seq %s " % code_seq )

        return code_seq

    # Read and parse the file
    @staticmethod
    def parseTransfFile(srcfile, typefile):
        has_ann = False

        debug("Parsing " + srcfile, name="parseTransfFile", level=1)

        # reading the file
        try:
            f = open(srcfile, 'r')
            srccode = f.read()
            f.close()
        except:
            sys.stderr.write("\x1B[00;31m" + "ERROR: could not open and read the file %s \n" % srcfile)
            sys.exit(1)

        debug("[ReadInput][parseTransfFile] finished reading transformed file : " + srcfile + " --- ")

        debug("[ReadInput][parseTransfFile] begin parsing transformed file --- ")

        # Parse trasnformed file (i.e. those on the tunning file)
        code_seq = TransfParser.parse(srccode, typefile)
        debug("[ReadInput][parseTransfFile] END parsing trasformed file  ---- ")

        #debug("len code_seq %d " % len(code_seq))
        #debug("code_seq %s " % code_seq )

        return code_seq

