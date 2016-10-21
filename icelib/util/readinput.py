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

            #TODO why this backup is here? Should remove it!
	    #bkp_filename =  os.path.basename(srcfile) + '.bkp'
	    #debug("Backup file is %s" % bkp_filename, pre='\n')
	    info("Parsing " + srcfile)

	    # reading the file
	    try:
		f = open(srcfile, 'r')
		srccode = f.read()
		f.close()
	    except:
		sys.stderr.write("\x1B[00;31m" + "ERROR: could not open and read the file %s " % srcfile)
		sys.exit(1)

	    debug(" --- finished reading source file : " + srcfile + " --- ")

	     # get annotation
	    debug(" --- begin parsing annotations --- ")

	    # Parse imperative annotations (i.e. vectorize pragmas, jit begin)
	    debug(" ---- parsing imperative annotations ---- ")
	    code_imp, has_ann = imp_annot_parser.ImpAnnotParser.parser(srccode,
								       typefile)
	    debug(" ---- END parsing imperative annotations ---- ")

	    debug("code_imp %s " % code_imp)

	    # Parse nonimperative annotations (i.e. those on the tunning file)
	    debug(" ---- parsing nonimperative annotations ---- ")
	    code_seq = annot_parser.AnnotParser.parser(code_imp, typefile)
	    debug(" ---- END parsing nonimperative annotations ---- ")

	    debug("len code_seq %d " % len(code_seq))
	    #debug("code_seq %s " % code_seq )

	    return code_seq

	# Read and parse the file
	@staticmethod
	def parseTransfFile(srcfile, typefile):
	    has_ann = False

	    info("[parseTransfFile] Parsing " + srcfile)

	    # reading the file
	    try:
		f = open(srcfile, 'r')
		srccode = f.read()
		f.close()
	    except:
		sys.stderr.write("\x1B[00;31m" + "ERROR: could not open and read the file %s " % srcfile)
		sys.exit(1)

	    debug(" --- finished reading transformed file : " + srcfile + " --- ")

	    debug(" --- begin parsing transformed file --- ")

	    # Parse trasnformed file (i.e. those on the tunning file)
	    code_seq = TransfParser.parse(srccode, typefile)
	    debug(" ---- END parsing trasformed file  ---- ")

	    #debug("len code_seq %d " % len(code_seq))
	    #debug("code_seq %s " % code_seq )

	    return code_seq

