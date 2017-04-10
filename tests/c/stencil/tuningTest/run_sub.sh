#!/bin/bash

#ice -d 3 -t tuning.yaml -r 10 mmc.c >  out.txt 2> out.err 
ice -d 2 -t tuning.yaml -r 1000 -f ./mytiming.py:getTimingStencil -i -g stencil3d.c
