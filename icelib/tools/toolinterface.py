
import logging
from abc import ABCMeta, abstractmethod

log = logging.getLogger("AbstractTool")

class AbstractTool(object):
    """ This is a superclass to all tools for static
        transformations
    """

    __metaclass__ = ABCMeta

    def __init__(self, name):
        log.debug("Init Tools class")
        self.toolname = name
