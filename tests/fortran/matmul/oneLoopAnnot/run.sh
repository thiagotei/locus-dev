#!/bin/bash

ice -d 3 -t tuning.yaml -r 1000 -u "_thiago"  -f ./mytiming.py:getTimingMatMul mm.f90 > out.txt
