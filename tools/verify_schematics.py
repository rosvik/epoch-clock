"""Check the two schematics together against the clock's netlist.

Reads the netlists KiCad exports from both schematics, joins J2 and J3 pin for pin
as the cables do, counts RV1 and U7 with the headers they plug into (J5, J6), and
compares every resulting net with netlist.json. Run `kicad-cli sch erc` as well:
this checks only the connections.

usage: verify_schematics.py netlist.json main.net display.net
  (each .net from `kicad-cli sch export netlist --format kicadsexpr`)
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from connectors import NODEMCU_PADS  # noqa: E402
from parts import OFF_BOARD  # noqa: E402
from sexpr import find, find_all, parse  # noqa: E402

want_doc = json.load(open(sys.argv[1]))
pad_to_name = {p: name for name, pads in NODEMCU_PADS.items() for p in pads}
header_to_part = {h: part for part, h in OFF_BOARD.items()}

parent = {}


def find_root(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find_root(a)] = find_root(b)


pins = []
for tag, path in (('main', sys.argv[2]), ('display', sys.argv[3])):
    nets = find(parse(open(path).read()), 'nets')
    for net in find_all(nets, 'net'):
        name = find(net, 'name')[1]
        for node in find_all(net, 'node'):
            ref, num = find(node, 'ref')[1], find(node, 'pin')[1]
            if ref in ('J2', 'J3'):
                key = ('cable', ref, num)                     # the same node on both boards
            elif ref == 'J1':
                if num not in pad_to_name:
                    if not name.startswith('unconnected-'):
                        sys.exit(f'J1 pad {num} is on {name} but the netlist leaves it unused')
                    continue
                key = ('pin', 'J1', pad_to_name[num])
            elif ref in header_to_part:
                key = ('pin', header_to_part[ref], num)       # RV1 and U7 plug in here, pin for pin
            else:
                key = ('pin', ref, num)
            union(key, (tag, 'net', name))
            pins.append(key)

got = defaultdict(set)
for key in set(pins):
    if key[0] == 'pin':
        got[find_root(key)].add(f'{key[1]}.{key[2]}')
got = {frozenset(v) for v in got.values() if len(v) > 1}
want = {frozenset(f'{r}.{n}' for r, n, _ in net['pins']) for net in want_doc['nets'] if len(net['pins']) > 1}
missing, extra = want - got, got - want
for m in sorted(missing, key=sorted):
    print('MISSING', sorted(m))
for e in sorted(extra, key=sorted):
    print('EXTRA', sorted(e))
print(f'{len(got)} nets across both schematics, {len(want)} expected:', 'MATCH' if not missing and not extra else 'MISMATCH')
sys.exit(0 if not missing and not extra else 1)
