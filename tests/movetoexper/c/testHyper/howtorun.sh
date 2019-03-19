#!/bin/bash
ice-locus-hyperopt.py -t matmul.locus -f matmul.c --debug  -o suffix -u '.ice' --search --ntests 2
