'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import re, unittest

import icelib.frontend.srccode.cparser.sourcecode as icecparser
from icelib.frontend.srccode.cparser.coderegion import CodeRegion

import logging
import sys

root = logging.getLogger()
root.setLevel(logging.DEBUG)

ch = logging.StreamHandler(sys.stdout)
ch.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s')
ch.setFormatter(formatter)
root.addHandler(ch)

class Test_readandparser(unittest.TestCase):

    def test_parse_pragma(self):
        string = "#pragma @ICE loop = matmul\n"
        res = icecparser.parsePragma(string)
        self.assertEqual(res, (CodeRegion.LOOP , 'matmul'))

        string = "#pragma @ICE block=urbana\n"
        res = icecparser.parsePragma(string)
        self.assertEqual(res, (CodeRegion.BLOCK, 'urbana'))

        string = "#pragma @ICE endblock\n"
        res = icecparser.parsePragma(string)
        self.assertEqual(res, icecparser.ENDBLOCK)


if __name__ == '__main__':
    unittest.main()
