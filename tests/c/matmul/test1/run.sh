#!/bin/bash

#ice -d 3 -t tuning.yaml -r 10 mmc.c >  out.txt 2> out.err 
ice -d 4 -t tuning.yaml -r 100 -f ./mytiming.p_getTimingMatMul  mmc.c >  out.txt 
