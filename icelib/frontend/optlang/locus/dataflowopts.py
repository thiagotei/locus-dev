'''

@author: thiago
'''
import logging, sys

from .locusast import ID, Block, IfStmt, AssignStmt, PrintStmt, Constant
from .locusvisitor import GenericVisitor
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

        # entry node is not invoked on the transfFunc
        entrynd.stmtsIN = []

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

        cls.dictfyReachDefs(entrynd)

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
        stmtsINlst = []
        curIN = bbIN
        for inst in bb.stmts:
            gen_i = set()
            kill_i = set()
            stmtsINlst.append(curIN)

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
        bb.stmtsIN = stmtsINlst
        return bb.OUT
    ###

    @classmethod
    def dictfyReachDefs(cls, root):
        """ Make the reaching definitions of each statement that is a set
            to become a dictionary indexed by var name.
            And add that as a field to the node.
        """
        def dictfy(node):
            newfield = []
            for stmt, IN in zip(node.stmts, node.stmtsIN):
                dicIN = {}
                for defn in IN:
                    name = defn.lvalue.name
                    if name not in dicIN:
                        dicIN[name] = []
                    #
                    dicIN[name].append(defn)
                ##
                newfield.append(dicIN)
            ##
            node.dictsIN = newfield
        ##

        LocusCFG.traverse(root, dictfy)
    ###

    @classmethod
    def write(cls, root, buf=sys.stdout):
        def writeFunc(node):
            buf.write("Node "+CFGBB.strType(node.type)+" "+str(node.unqid)+":\n")
            for i, inst in enumerate(node.stmts):
                buf.write("  in: {"+", ".join([str(x.unqid) for x in
                    node.stmtsIN[i]])+"}\n")
                #buf.write("  dictin: "+str(node.dictsIN[i])+"\n")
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
    def exec(cls, root, bblst=None):
        """Expect CFG with reaching definitions on each statement for each bb node.
           Return CFG with constants replacing a variable as long as all the reching definitions
           for a variable were defined by the same constant value.
           Useful apply constant folding along with constant propagation.
           This does not change the structure of the CFG.
        """

        replcnt = 0

        # create a list of blocks
        if not bblst:
            bblst = LocusCFG.listfycfg(root)
        #

        # go through basic blocks
        for bb in bblst:
            # got through statements
            for stmt, IN in zip(bb.stmts, bb.dictsIN):
                # is there IDs in statement's rhs?
                visIDs = GenericVisitor(ID)
                visIDs.visit(stmt)

                # go throught the ids of current stmt
                for n_pa_id, n_id in visIDs.values:
                    # get the reaching defs for the id
                    if n_id.name in IN:
                        val = None
                        replace = True

                        # go through all reching defs and 
                        # check if they have the same constant
                        # value of their RHS.
                        for defn in IN[n_id.name]:
                            rval = defn.rvalue
                            #print("stmt: ",stmt," defn: ",defn, "rval: ", rval)
                            # get the 1st rhs
                            if val is None:
                                val = rval
                            #
                            if not isinstance(rval, Constant) or\
                                    val != rval:
                                replace = False
                                #print("break?!",isinstance(rval, Constant),
                                #        type(rval),val!=rval)
                                break
                            #

                            val = defn
                        ##

                        # do they have same value? 
                        # yes, replace! no, forget it
                        if replace:
                            #print("Replace! ", n_id," -> " ,  rval)
                            n_pa_id.replace(n_id, rval)
                            replcnt += 1
                        #
                    ##
                ##

            ##
        ##
        return replcnt
    ###

#endclass
