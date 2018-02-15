'''

@author: thiago
'''

import logging,sys
from annotparser import AnnotParser

log = logging.getLogger('ReadSrcFile')

class ReadSrcFile(object):

	def __init__(self):
		pass

	@staticmethod
	def parseSrcFile(srcfilename, filetype):
		code = None
		# reading the file

		with open(srcfilename, 'r') as f:
			srccodebuf = f.read()

		try:
			code = AnnotParser.parser(srccodebuf, filetype)
		except Exception as e:
			log.error("Problem parsing the file %s - %s .", srcfilename, e )
		else:
			code.srcfilename = srcfilename
			code.filetype = filetype

		return code
