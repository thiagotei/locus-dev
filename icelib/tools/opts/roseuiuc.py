'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging
from opttoolinterface import AbstractOptTool
from icelib.optspace.parameters import Parameter

log = logging.getLogger("RoseUiuc")

class RoseUiuc(AbstractOptTool):

    def __init__(self):
#        AbstractOptTool.__init__(self, "RoseUiuc")
        log.debug("RoseUiuc init")

    class Interchange(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Interchange haha")

    class Stripmine(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("Stripmine haha")

    class UnrollAndJam(object):

        param_type = Parameter.PRIMITIVE

        def __init__(self):
            log.debug("UnrollAndJam haha")

