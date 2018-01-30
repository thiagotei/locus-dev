'''

@author: thiago
'''

import logging
from annotparser import AnnotParser

log = logging.getLogger('ReadSrcFile')

class ReadSrcFile(object):

	def __init__(self):
		pass

	@staticmethod
	def parseSrcFile(srcfilename, typefile):
		code = None
		# reading the file
		try:
			f = open(srcfilename, 'r')
			srccodebuf = f.read()
			f.close()
			code = AnnotParser.parser(srccodebuf, typefile)
		except Exception as e:
			log.error("could not open and read the file %s - %s .", srcfilename, e )

		code.srcfilename = srcfilename	
		return code
