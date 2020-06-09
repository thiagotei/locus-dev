'''
@author: thiago
'''

import hashlib, os, logging, socket

log = logging.getLogger(__name__)

def hashmycfg(cfg):
    m = hashlib.sha256()
    for k, v in sorted(cfg.items()):
        m.update(str(k).encode())
        m.update(str(v).encode())
        #m.update(str().encode())
        m.update(b"|")
    ##
    return m.hexdigest()
###

def createDBDir(args):
    """ The database dir is to store data about multiple searches in
        a single place. Later the results can be used by another searches.
    """
    if args.database is None:
        #args.database = 'sqlite://' #in memory
        if not os.path.isdir('locus.db'):
            os.mkdir('locus.db')
        #
        args.database = 'sqlite:///' + os.path.join('locus.db',
              socket.gethostname() + '.db') 

    if '://' not in args.database:
        args.database = 'sqlite:///' + args.database
###


def hashlocusfile(locfilename):
    lochash = None
    outlocwspace = ""
    with open(locfilename,'r') as locinp:
        outlocbuf = ""
        for line in locinp:
            #new_line = line.split("#")[0].replace(" ","").rstrip()
            new_line = line.split("#")[0]
            outlocwspace += new_line
            outlocbuf += new_line.replace(" ","").rstrip()
        ##
        lochash = hashlib.sha256(outlocbuf.encode('utf-8')).hexdigest()
    ##
    return lochash, outlocwspace
###

