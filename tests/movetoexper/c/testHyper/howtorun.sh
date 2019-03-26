#!/bin/bash
ice-locus-hyperopt.py -t matmul-vs2.locus -f matmul.c --debug  -o suffix -u '.ice' --search --ntests 2
