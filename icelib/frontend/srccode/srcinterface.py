'''

@author: thiago

'''
import logging, sys, itertools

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

	def deleteCodeRegion(self, cr):
		index = self.getCodeRegionIndex(cr)
		del self.__code_seq[index]

	def addBeforeCodeRegion(self,newcr,oldcr):
		index = self.getCodeRegionIndex(oldcr)
		self.addCodeRegion(newcr, index)

	def addAfterCodeRegion(self,newcr,oldcr):
		index = self.getCodeRegionIndex(oldcr)
		self.addCodeRegion(newcr, index+1)

	def getCodeRegionIndex(self,cr):
		ret = [i for i,x in enumerate(self.__code_seq) if cr == x]
		length = len(ret)
		if length > 1:
			log.warn("found multiple - {} - coderegions equal.".format(len(ret)))
			raise LookupError
		elif length < 1:
			raise IndexError
		return ret[0]
#		tmp = self.__code_seq.index(cr)
#		while tmp:
#			ret.append(tmp)
#			tmp = 
#		return self.__code_seq.index(cr)

	#FIXED This does not work when they have different number of coderegions. 
	# Very often code regions are added to srccode as optimizations occur.
	# Reimplement this by checking only the annotated regions.
	def makeMetadataCoherent(self, other):
		if self.srcfilename <> other.srcfilename:
			self.srcfilename = other.srcfilename
		if self.filetype <> other.filetype:
			self.filetype = other.filetype
		
		selfcrannoted = []
		for secr in self.__code_seq:
			if secr.annotated:
				selfcrannoted.append(secr)

		othercrannoted = []
		for otcr in other.__code_seq:
			if otcr.annotated:
				othercrannoted.append(otcr)

		# Just check metadata of the code regions
		for secr, otcr in itertools.izip(selfcrannoted, othercrannoted):
			if not secr.check(otcr):
				log.warn("coderegions are different!")
#				return False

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

	def __getitem__(self, key):
		return self.__code_seq[key]

	


