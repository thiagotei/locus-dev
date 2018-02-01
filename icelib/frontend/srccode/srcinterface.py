'''

@author: thiago

'''

class SourceCode(object):
	''' This represents source code that can have places for optimizations.'''

	def __init__(self):
		self.__code_seq = []
		self.srcfilename = None

	def addCodeRegion(self,cr):
		self.__code_seq.append(cr)
	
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
	


