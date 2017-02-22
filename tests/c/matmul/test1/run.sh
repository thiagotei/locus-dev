#!/bin/bash

#ice -d 3 -t tuning.yaml -r 10 mmc.c >  out.txt 2> out.err 
ice -d 3 -t tuning.yaml -r 100 -f ./mytiming.py:getTimingMatMul  mmc.c >  out.txt 
