'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, os

from icelib.util.constants import ICE_CACHE_DIR_NAME

log = logging.getLogger("GenCache")

class GenCache(object):
    """ Generate hash and print out code regions in cache directory. """

    cachedirname = None

    def __init__(self):
        pass

    @staticmethod
    def fillcache(srccode, args):
        """ . """

        log.info("start")

        for coreg in srccode.annotated():
            # Gen hash

            # print out to the cache dir the code region.
            buf = coreg.getCodeString(srccode.filetype)
            with open(GenCache.cachedirname+"/"+coreg.label+".txt", 'w') as f:
                f.write(buf)

        #endfor
        log.info("end")

    @staticmethod
    def createcachedir(optfile):
        if not os.path.isdir("./"+ICE_CACHE_DIR_NAME):
            os.mkdir("./"+ICE_CACHE_DIR_NAME)
            log.info("Created cache dir.")
        else:
            log.info("Cache dir existed.")
        #endif

        # Create a dir for the current opt file.
        GenCache.cachedirname = "./"+ICE_CACHE_DIR_NAME+"/"+optfile
        if os.path.isdir(GenCache.cachedirname):
            import shutil
            shutil.rmtree(GenCache.cachedirname)
        #endif

        os.mkdir(GenCache.cachedirname)
        log.info("Created cache dir for opt file "
                "{}.".format(optfile))
