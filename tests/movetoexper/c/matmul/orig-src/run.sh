#!/bin/bash

#for i in 100 200 400 800 1000 1200 1400 1600 2000; do 
for i in  100; do 
    make clean
    sed "s/CRAZY/${i}/g" base_mmc.c > mmc.c 
    sleep 2
    make    
    ./mmc
done
