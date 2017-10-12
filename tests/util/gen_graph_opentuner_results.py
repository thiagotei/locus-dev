#!/usr/bin/env python

import argparse
import matplotlib.pyplot as plt
from sys import stdout,exit
import re


def miner(exprs, pos, input):
    assert(len(exprs) == len(pos)), "Position and expression dont have the same size."
    status = 0
    found_number = [[] for x in range(len(exprs))]
    for line in input:
#   print line        
        if status % 100 == 0:
            stdout.write("\r%d lines read" % status)
            stdout.flush()
        for e in range(len(exprs)):
            #res1 = exprs[e].findall(line)
            res1 = exprs[e].search(line)
           # print res1
            if(res1):
             #   print res1
             #   for r in res1:
                my_r = re.split(' ',line)
#       print my_r
                f_p = []
                for p in pos[e]:
#                    print p
                    #found_number[e].append(float(my_r.pop(1)))                 
                    #print field
                    #print field[1], " ", field[0]
                    f_p.append(p[1](my_r[p[0]]))
                found_number[e].append(f_p)
        status = status +1
    stdout.write("\nEnd {} lines read.\n".format(status))
    # Found number has list of list of list. The first list holds a list to each pattern, 
    # second list holds a list to each line result for each pattern,
    # the third list hold a position for each field on the line (defined in the pos variable).
    return found_number



parser = argparse.ArgumentParser(description="Overtime stats")
#parser.add_argument('--infile', type=argparse.FileType('r'),
parser.add_argument('infile', type=str,
                    help='input file required from the ice.')

re_qr2bi = re.compile("Baseline result metric compiler")
re_tests = re.compile("\[OpenTunerTool\] Run cfg_id:")

list_exprs = []
pos = []

list_exprs.append(re_qr2bi)
list_exprs.append(re_tests)
pos.append([(6,str),(8,str),(9,float)])
pos.append([(3,int),(5,float),(7,str)])

args = parser.parse_args()
with open(args.infile, 'r') as inp:
    the_results = miner(list_exprs, pos, inp)


list_baseline = the_results[0]
list_time_results = the_results[1]

# results per compiler
cc_results = {}

cc_pos = 2
time_pos = 1

# one serie for each compiler
for res in list_time_results:
    if res[cc_pos] not in cc_results:
        cc_results[res[cc_pos]] = []

    cc_results[res[cc_pos]].append(res[time_pos])

max_tests = 0
for res, times in cc_results.iteritems():
    if len(times) > max_tests:
        max_tests = len(times)

cc_best_variant = {}
for res, times in cc_results.iteritems():
    if res not in cc_best_variant:
        cc_best_variant[res] = []
    min_ = float("inf") 
    for t in times:
        if t < min_:
            min_ = t
        cc_best_variant[res].append(min_)

x = range(1,max_tests+1)

#print the_results
#print list_time_results
print list_baseline
#print cc_results
#print cc_best_variant

#print x

#exit(0)
#plt.fig(1)
#for res, times in cc_results.iteritems():
for res, times in cc_best_variant.iteritems():
    plt.plot(x, times, marker='o', linestyle='--', label=res)

for b in list_baseline:
    if b[1] == '-O3:':
        times = [b[2] for i in range(1, max_tests+1)]
        plt.plot(x,times,linestyle='--', label=b[0]+" "+b[1])
      

plt.xlabel("Best Variant/Time")
plt.ylabel("Execution time (sec)")
plt.xlim([0.5,max_tests+0.5])
#plt.axhline(y=5)
#plt.text(10.1,0,'blah',rotation=90)
#plt.text(5.1,1,'blah')
plt.title(args.infile)
plt.legend()
plt.show()
#plt.savefig(args.infile+'.pdf')
#plt.close()




# print stats
# max min lowest 

