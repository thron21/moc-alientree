#!/usr/bin/env python3
"""Rebrickable CSV (Part,Color,Quantity) from the LDraw model.

    python3 make_bom.py model.ldr out.csv

All colours used here (0, 2, 5, 10, 19, 27, 28, 29, 34, 35, 43, 70, 71, 72, 73, 288, 308, 326,
330) have the same id in Rebrickable as in LDraw, so codes pass through unchanged.
"""
import sys
from collections import Counter

cnt = Counter()
for line in open(sys.argv[1]):
    t = line.split()
    if len(t) == 15 and t[0] == '1':
        cnt[(t[14][:-4], int(t[1]))] += 1
with open(sys.argv[2], 'w') as f:
    f.write('Part,Color,Quantity\n')
    for (p, c), n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        f.write(f'{p},{c},{n}\n')
print(f'{sum(cnt.values())} parts in {len(cnt)} lots -> {sys.argv[2]}')
