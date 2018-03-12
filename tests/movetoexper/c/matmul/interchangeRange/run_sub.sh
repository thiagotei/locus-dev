#!/bin/bash

 ice -d 3 -t tuning.yaml -r 1000 -f ./mytiming.py:getTimingMatMul -g  mmc.c > output.txt
