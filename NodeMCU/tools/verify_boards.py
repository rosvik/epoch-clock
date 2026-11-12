"""Check the two boards together against the clock's netlist.

Reads the pad nets from both .kicad_pcb files, joins J2 and J3 pin for pin as the
cables do, and compares every resulting net with nets-nodemcu.json (the
KiCad schematic's netlist with the NodeMCU changes). KiCad's DRC separately checks
that the copper on each board really connects each net and shorts none.

usage (KiCad's Python): verify_boards.py nets-nodemcu.json main.kicad_pcb display.kicad_pcb
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from connectors import NODEMCU_PADS  # noqa: E402

want_doc = json.load(open(sys.argv[1]))
pad_to_name = {p: name for name, pads in NODEMCU_PADS.items() for p in pads}

parent = {}


def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find(a)] = find(b)


pins = []
for tag, path in (('main', sys.argv[2]), ('display', sys.argv[3])):
    b = pcbnew.LoadBoard(path)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith('H'):
            continue
        for p in fp.Pads():
            net = p.GetNetname()
            if not net:
                continue
            if ref in ('J2', 'J3'):
                key = ('cable', ref, p.GetNumber())        # the same node on both boards
            elif ref == 'J1':
                key = ('pin', 'J1', pad_to_name[p.GetNumber()])
            elif ref == 'J5':
                key = ('pin', 'RV1', p.GetNumber())       # the brightness pot plugs in here
            elif ref == 'J6':
                key = ('pin', 'U7', p.GetNumber())        # the GPS module plugs in here
            else:
                key = ('pin', ref, p.GetNumber())
            union(key, (tag, 'net', net))
            pins.append(key)

got = defaultdict(set)
for key in set(pins):
    if key[0] == 'pin':
        got[find(key)].add(f'{key[1]}.{key[2]}')
got = {frozenset(v) for v in got.values() if len(v) > 1}
want = {frozenset(f'{r}.{n}' for r, n, _ in net['pins']) for net in want_doc['nets'] if len(net['pins']) > 1}
missing, extra = want - got, got - want
for m in sorted(missing, key=sorted):
    print('MISSING', sorted(m))
for e in sorted(extra, key=sorted):
    print('EXTRA', sorted(e))
print(f'{len(got)} nets across both boards, {len(want)} expected:', 'MATCH' if not missing and not extra else 'MISMATCH')
sys.exit(0 if not missing and not extra else 1)
