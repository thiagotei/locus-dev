'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import logging, sys, itertools

try:
    from pycparser import c_parser, c_ast, parse_file, c_generator
except ImportError, e:
    print "You need to install pycparser (I've used pip for it)!"
    raise

from icelib.frontend.srccode.srcinterface import SourceCodeInterface
from icelib.frontend.srccode.cparser.coderegion import CodeRegion

log = logging.getLogger("SourceCodeCParser")

ENDBLOCK = 1003 # this to help the prama parser

class SourceCode(SourceCodeInterface):
    ''' This represents source code that can have places for optimizations.
        It only keeps the annotated code regions.
    '''

    def __init__(self, name=None, ft=None):
        super(SourceCode, self).__init__(name, ft)
        # Represents a list of code regions
        self.__code_regions = []

    def readandparse(self):
        # TODO save the includes and put a function as a mark.

        # Gen the AST
        ast = parse_file(filename, use_cpp=True,
                     cpp_args=r'-I./fake_libc_include')

        v  = PragmaVisitor()


    def unparseandwrite(self):
        pass


class PragmaVisitor(c_ast.NodeVisitor):
    
    def __init__(self):
        self.current_parent
        self.blockstack = [] # To know which block code region is ending

    def generic_visit(self, node):
        if isinstance(node, c_ast.Pragma):
            node.show()

            pragmainfo = parsePragma(node.string)
            if pragmainfo:
                ptype, pname = pragmainfo
                print("pragmainfo: ",pragmainfo)
                # self.current_parent.show()
                print(self.current_parent)
                if isinstance(self.current_parent, c_ast.Compound):
                    try:
                        posindex = []
                        index = self.current_parent.block_items.index(node)
                        while index:
                            posindex.append(index)
                            index = self.current_parent.block_items.index(node, index+1)
                    except ValueError, e:
                        pass

                    # Get all indexes of all nodes referring the pragma with same
                    # annotations. Just change the 1st one.
                    if posindex:
                        if len(posindex) > 1: printf("Warning! Found multiple objects on"
                                "the list! Using the 1st one.")
                        index = posindex[0]
                        if index < len(self.current_parent.block_items)-1:
                            # Remove the following stmt to become child of the
                            # label.
                            labelchild = self.current_parent.block_items[index+1]
                            self.current_parent.block_items.pop(index+1)

                            self.current_parent.block_items.pop(index)
                            label = c_ast.Label(self.labelbasename 
                                    +str(self.labelindex),
                                    labelchild,
                                    node.coord)
                            self.labelindex += 1
                            self.current_parent.block_items.insert(index, label)

    #                self.current_parent.block_items.remove(node)
                    print("removed {}".format(node))
                    return True

        oldparent = self.current_parent
        self.current_parent = node
#        print(node)
        ret = False
        for name, c in node.children():
#            print(name)
            ret = self.visit(c)
            if ret: break
        self.current_parent = oldparent
        return ret

def parsePragma(string):
    import re
    __annot_mod_block = '(block)[ \t]*=[ \t]*(\w+)'
    __annot_mod_endblock = '(endblock)'
    __annot_mod_loop = '(loop)[ \t]*=[ \t]*(\w+)'
    __annot_begin_c = r'^[ \t]*#pragma[ \t]+@ICE[ \t]*('\
    +__annot_mod_block+'|'\
    +__annot_mod_endblock+'|'\
    +__annot_mod_loop+')[ \t]*\n'

    __annot_begin_c_re = re.compile(__annot_begin_c, flags=re.MULTILINE)

    match = __annot_begin_c_re.search(string)
    if not match:
#        print "No match"
        return None

    log.debug("{}".format(match.groups()))

    # Regex Group | Mean
    #       2     | block
    #       3     | block label
    #       4     | endblock
    #       5     | loop 
    #       6     | loop label
    if match.group(2) and match.group(3):
        return (CodeRegion.BLOCK, match.group(3))
    elif match.group(4):
        return (ENDBLOCK)
    elif match.group(5) and match.group(6):
        return (CodeRegion.LOOP, match.group(6))
    else:
        log.error("Not found the correct matches!")
        return None
