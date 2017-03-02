#!/bin/bash

#ice -t tuning.yaml -u "_thiago" -v -f ./mytiming.py:getTimingMatMul -d 2 -a 1023 -r 100 -g  mmc.c > out.txt
ice -t tuning.yaml -u "_thiago" -v -f ./mytiming.py:getTiming -d 5  -r 100 -g  main.cpp > out.txt
