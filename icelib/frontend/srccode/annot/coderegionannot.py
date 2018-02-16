'''

@author: thiago

'''
import logging, sys

from icelib.util.constants import ICE_CODEFILE_C, ICE_CODEFILE_CXX,\
ICE_CODEFILE_F, stringCodefile

log = logging.getLogger("CodeRegionAnnot")

class CodeRegionAnnot(object):
	''' This represents source code that can have annotations to express places for optimizations.'''

	def __init__(self, buf=None, annted=False, lstart=None, lend=None,\
			annotinfo=None):
		self.buffer = buf
		self.linestart = lstart
		self.lineend = lend
		self.annotated = annted
		self.annotinfo = annotinfo
		self.printannot = True
	
	def __str__(self):
		ret = "===\n"
		for key, var in self.__dict__.iteritems():
			ret = ret + str(key) + ": " + str(var) + "\n"
		return ret

	def getCodeString(self, typefile):
	#	log.debug("filetype {}".format(stringCodefile(typefile)))
		if self.annotated and self.printannot:
			annotid  = "undef"
			endannot = "undef"
			if self.annotinfo.type == Annot.BLOCK:
				annotid = "block="+self.annotinfo.ident
				endannot = "endblock"
			elif self.annotinfo.type == Annot.LOOP:
				annotid = "loop="+self.annotinfo.ident
				endannot = "endloop"
			else:
				log.error("Annotation type unrecognized.")
				sys.exit(1)

			precode = "undef"
			poscode = "undef"
			if typefile == ICE_CODEFILE_C or \
				typefile == ICE_CODEFILE_CXX:
				precode = "#pragma @ICE "+ annotid  +'\n'
				poscode = "#pragma @ICE "+ endannot +'\n'
			elif typefile == ICE_CODEFILE_F:
				precode = "! @ICE " + annotid  + "\n"
				poscode = "! @ICE " + endannot + "\n"
			else:
				log.error("Typefile unrecognized.")
				sys.exit(1)

			return precode + self.buffer + poscode

		else:
			return self.buffer


class Annot(object):
	'''This represents the annotation on source code 
		Ident is the name of the annotation and the type could be loop or block.
		The annotation might accept other info that will be put in a dict.
	'''
	LOOP=0
	BLOCK=1

	def __init__(self, ident, itype, keys):
		self.ident = ident
		self.type = itype
		self.keys = keys

