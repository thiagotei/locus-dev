'''

@author: thiago

'''
import logging, sys

log = logging.getLogger("CodeRegionAnnot")

class CodeRegionAnnot(object):
	''' This represents source code that can have annotations to express places for optimizations.'''

	def __init__(self, buf=None, annted=False, lstart=None, lend=None, annotinfo=None):
		self.buffer = buf
		self.linestart = lstart
		self.lineend = lend
		self.annotated = annted
		self.annotinfo = annotinfo
	
	def __str__(self):
		ret = "===\n"
		for key, var in self.__dict__.iteritems():
			ret = ret + str(key) + ": " + str(var) + "\n"
		return ret

	def getCodeString(self):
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

