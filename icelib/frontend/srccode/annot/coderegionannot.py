'''

@author: thiago

'''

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

