'''

@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import re, unittest, sys, logging

if '.' not in sys.path:
    sys.path.insert(0,'.')
if '..' not in sys.path:
    sys.path.insert(0, '..')

from icelib.frontend.srccode.cparser.coderegion import CodeRegion
import icelib.frontend.srccode.cparser.sourcecode as icecparser
from icelib.util.constants import ICE_CODEFILE_C

code1=r'''
double matA[100*100], matB[100*100], matC[100*100];

double mysecond(void);
void dummy(double *a, double *b, double *c);

int main(int argc, char *argv[])
{
    double tStart, tEnd, tLoop, rate, t;
    int    i, j, k, tests;

#pragma @ICE block=rep
    for (i=0; i<100; i++)
        for (j=0; j<100; j++) {
            matA[(i)*100+j] = 1.0 + i;
            matB[(i)*100+j] = 1.0 + j;
            matC[(i)*100+j] = 0.0;
        }
#pragma @ICE endblock

    tLoop = 1.0e10;
    for (tests=0; tests<maxTest; tests++) {
        tStart = mysecond();
#pragma @ICE loop=matmul
        for (i=0; i<100; i++)
            for (j=0; j<100; j++) {
                for (k=0; k<100; k++)
                    matC[(i)*100+j]+= matA[(i)*100+k] * matB[(k)*100+j];
                }
        tEnd = mysecond();
        t = tEnd - tStart;
        dummy(matA, matB, matC);
        if (t < tLoop) tLoop = t;
    }
        
    return 0;
}
'''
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

    def test_gen_coderegs(self):
        sr =  icecparser.SourceCode('mmc_fake.c', ICE_CODEFILE_C)
#        sr =  SourceCode('tests/refact/mmc.c', ICE_CODEFILE_C)
        sr.parseandtraverse(code1)
        #sr.readandparse()

        for cr in sr:
            root.debug(cr)

if __name__ == '__main__':
    unittest.main()



