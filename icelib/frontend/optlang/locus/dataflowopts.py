'''

@author: thiago
'''
import logging, sys

from .locusast import Block, IfStmt, AssignStmt, PrintStmt
from .locuscfg import LocusCFG, CFGBB

log = logging.getLogger("DataflowOpts")

class ReachingDefs():

    def __init__(self):
        pass

    @classmethod
    def exec(cls, root, bblst=None, preds=None, alldefs=None):
        """Input is the entry node of cfg.
           Saves IN for each instruction on each basic block.
           Saves OUT for each block.
        """

        # create a list of blocks
        if bblst is None:
            bblst = LocusCFG.listfycfg(root)
        #

        if not bblst:
            log.warning("CFG basic block list is empty.")
            return None
        #

        IN = {}
        OUT = {}
        entrynd = bblst[0]
        if not entrynd.isentry():
            log.warning("Something is weird! First node should be the "
                        "entry.Interrupted analysis.")
            return None
        #endif

        # empty OUT for all basic blocks
        for bb in bblst:
            OUT[bb.unqid] = set()
        ##

        if preds is None:
            preds = LocusCFG.predecessors(entrynd)

        if alldefs is None:
            alldefs = LocusCFG.getdefs(entrynd)

        changed = True # changes in OUT
        while changed:
            changed = False
            for bb in bblst:
                if not bb.isentry():
                    #
                    # IN[bb] = U OUT[all predecessors]
                    #
                    IN = set()
                    for p in preds[bb.unqid]:
                        IN |= OUT[p.unqid]
                    ##

                    prevOUT = OUT[bb.unqid]

                    #
                    # OUT[bb] = gen(bb) U (IN[bb] - kill(bb))
                    #
                    OUT[bb.unqid] = cls.transfFuncBB(bb, IN, alldefs)

                    if prevOUT != OUT[bb.unqid]:
                        changed = True
                    #
                #
            ##
        #endwhile

        return entrynd
    ###

    @classmethod
    def transfFuncBB(cls, bb, bbIN, alldefs):
        """ The gen part of the transfer function of reaching definitions.
            Expect reference to bb, IN of the basic block, and dict with all the
            definitions in the program.
            Return bbOUT and save instOUT for each instruction in the bb.
        """
        # list of IN for each instruction
        instrsINlst = []
        curIN = bbIN
        for inst in bb.instrs:
            gen_i = set()
            kill_i = set()
            instrsINlst.append(curIN)

            if isinstance(inst, AssignStmt):
                varname = inst.lvalue.name

                # calc gen_i
                gen_i.add(inst)

                # calc kill_i
                kill_i = set(alldefs[varname].values())
            #

            instOUT = gen_i | (curIN - kill_i)
            curIN = instOUT
        ##

        # bbOUT is the OUT of the last instruction
        # save this on the bb
        bb.OUT = curIN
        bb.instrsIN = instrsINlst
        return bb.OUT
    ###

    @classmethod
    def write(cls, root, buf=sys.stdout):
        def writeFunc(node):
            buf.write("Node "+CFGBB.strType(node.type)+" "+str(node.unqid)+":\n")
            for i, inst in enumerate(node.instrs):
                buf.write("  in: {"+", ".join([str(x.unqid) for x in
                    node.instrsIN[i]])+"}\n")
                buf.write("  inst "+ str(inst.unqid)+": "+str(inst)+"\n")
                buf.write("  ==\n")
            ##
            if node.true is not None:
                buf.write("  True: "+str(node.true.unqid)+"\n")
            #
            if node.false is not None:
                buf.write("  False: "+ str(node.false.unqid)+"\n")
            #

        LocusCFG.traverse(root, writeFunc)
    #enddef
#endclass

class ConstantProp():

    def __init__():
        pass

    @classmethod
    def exec(cls, root, bblst=None, alldefs=None):
        """Expect CFG with reaching definitions on each statement for each bb node.
           Return CFG with constants replacing a variable as long as all the reching definitions
           for a variable were defined by the same constant value.
           Useful apply constant folding along with constant propagation.
           This does not change the structure of the CFG.
        """

        # create a list of blocks
        if bblst is None:
            bblst = LocusCFG.listfycfg(root)
        #

        if alldefs is None:
            alldefs = LocusCFG.getdefs(root)
        #

        # go through basic blocks
        for bb in bblst:
            # got through instructions
            for inst, IN in zip(bb.instrs, bb.instrsIN):

                 pass
            ##
        ##
    ###

#endclass
