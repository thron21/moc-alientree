#!/usr/bin/env python3
"""Rebrickable CSV (Part,Color,Quantity,Is Spare) from the LDraw model.

    python3 make_bom.py model.ldr out.csv

* Colours: LDraw codes are turned into Rebrickable colour ids (repair pass of 2026-12-21):
  Olive Green 330 -> 326, Yellowish Green 326 -> 158, Trans-Light Blue 43 -> 41. All the other
  codes used by the model are the same in both.
* Parts: LDraw-only names are turned into Rebrickable part numbers (PART_MAP). Each run of ribbed hose
  segments (71944k01 ... 71944k01) becomes one ribbed hose of the nearest standard length.
* Output: LF line ends, no quotes, Is Spare = False.
"""
import sys
from collections import Counter

COLOUR_MAP = {330: 326, 326: 158, 43: 41}
PART_MAP = {'6143': '3941', '3040b': '3040', '4085c': '4085', '30367a': '30367'}
# ribbed hose: (length in LDU, part) from the LDraw library
HOSES = [(36.2, '72504'), (55.0, '72706'), (80.0, '71952'), (98.8, '72853'), (117.5, '71944'),
         (155.0, '71951'), (180.0, '71917'), (198.8, '71949'), (217.5, '71986'), (236.2, '71819'),
         (255.0, '71945'), (280.0, '71923'), (298.8, '71946'), (317.5, '71947'), (336.2, '22900'),
         (355.0, '72039'), (373.8, '43675'), (473.8, '23397'), (517.5, '33763'), (630.0, '22678')]

def hose_part(nseg):
    length = nseg * 6.25
    return min(HOSES, key=lambda h: abs(h[0] - length))[1]

cnt = Counter(); run = None
for line in open(sys.argv[1]):
    t = line.split()
    if len(t) != 15 or t[0] != '1':
        continue
    part, col = t[14][:-4].lower(), int(t[1])
    if part.startswith('71944k0'):
        if run is None:
            run = [col, 1]
        else:
            run[1] += 1
            if part == '71944k01':                    # closing end segment
                cnt[(hose_part(run[1]), run[0])] += 1; run = None
        continue
    cnt[(PART_MAP.get(part, part), col)] += 1

with open(sys.argv[2], 'w', newline='\n') as f:
    f.write('Part,Color,Quantity,Is Spare\n')
    for (p, c), n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        f.write(f'{p},{COLOUR_MAP.get(c, c)},{n},False\n')
print(f'{sum(cnt.values())} parts in {len(cnt)} lots -> {sys.argv[2]}')
