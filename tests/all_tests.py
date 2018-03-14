#!/usr/bin/env python
'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import sys, unittest

sys.path[0:0] = ['.', '..']

suite = unittest.TestLoader().loadTestsFromNames(
        ['test_cparser_sourcecode',
        'test_regex_sourcecode'
        ]
)

testresult = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if testresult.wasSuccessful() else 1)

