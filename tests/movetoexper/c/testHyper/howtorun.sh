#!/bin/bash
#ice-locus-hyperopt.py -t matmul-vs2.locus -f matmul.128.c --tfunc mytiming.py:getTimingMatMul --debug  -o suffix -u '.ice' --search --ntests 5
ice-locus-hyperopt.py -t matmul.locus -f matmul.c  --tfunc mytiming.py:getTimingMatMul --debug  -o suffix -u '.ice' --search --ntests 1 --initseed #--convonly
