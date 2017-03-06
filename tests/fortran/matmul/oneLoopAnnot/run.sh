#!/bin/bash

ice -d 4 -t tuning.yaml -r 1000 -u "_thiago"  -f ./mytiming.py:getTimingMatMul mm.f > out.txt
