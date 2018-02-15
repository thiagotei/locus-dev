'''

@author: thiago

'''
import logging, sys

log = logging.getLogger("SourceCode")

class SourceCode(object):
	''' This represents source code that can have places for optimizations.'''

	def __init__(self):
		self.__code_seq = []
		self.srcfilename = None
		self.filetype = None

	def addCodeRegion(self, cr, index=None):
		''' If no index provided is equivalent to append. '''
		pos = len(self.__code_seq) if index is None else index
		self.__code_seq.insert(pos, cr)

#	def addCodeRegionIndex(self,cr,pos):
#		self.__code_seq.insert(pos,cr)

	def replaceCodeRegion(self, oldcr, newcr):
		index = self.getCodeRegionIndex(oldcr)
		self.__code_seq[index] = newcr

	def addBeforeCodeRegion(self,newcr,oldcr):
		index = self.getCodeRegionIndex(oldcr)
		self.addCodeRegion(newcr, index)

	def getCodeRegionIndex(self,cr):
		return self.__code_seq.index(cr)
	
	def dumpAll(self):
		for c in self.__code_seq:
			print c

	def __iter__(self):
		return self.__code_seq.__iter__()

	def __str__(self):
		ret = ""
		for c in self.__code_seq:
			ret = ret + str(c)
		return ret
#		return "SourceCode being called!"
	


