import re

def getTimingMatMul(std, error):
    r = re.search('.*Time.*',std)
    m = []
    if r:
       m = re.split('\s*', r.group())
    result = 'N/A'
    if m and len(m) >= 3:
       result = float(m[2])

    return result


