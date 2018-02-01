
import logging
from abc import ABCMeta, abstractmethod

log = logging.getLogger("AbstractOptTool")

class AbstractOptTool(AbstractTool):
    """ This is a superclass to all optimization tools.
    """

    __metaclass__ = ABCMeta

    def __init__(self, name):
        AbstractTool.__init__(self, name)
        log.debug("Init OptTools class")
