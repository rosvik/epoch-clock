"""Check the two boards together against the clock's netlist.

Reads which ports each board connects from its built circuit.json, joins J2 and J3
pin for pin as the cables do, and compares every resulting net with
tools/netlist.json. KiCad's DRC (check.sh) separately checks that each board's
copper really connects each net and shorts none.

The boards take their connections from netlist.json, so this mainly checks the
cable pinouts in lib/connectors.ts, the NodeMCU pad map, and that no part was
left out or wired twice.

usage: verify_netlist.py ../tools/netlist.json dist/main/circuit.json dist/display/circuit.json
"""
import json
import re
import sys
from collections import defaultdict

want_doc = json.load(open(sys.argv[1]))
OFF_BOARD = {'J5': 'RV1', 'J6': 'U7'}  # the brightness pot and the GPS module plug in here
DIODE_PINS = {'cathode': '1', 'anode': '2'}

parent = {}


def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find(a)] = find(b)


def port_key(ref, port):
    if ref in ('J2', 'J3'):
        return ('cable', ref, str(port['pin_number']))  # the same node on both boards
    if ref == 'J1':
        return ('pin', 'J1', re.sub(r'_\d+$', '', port['name']))  # G_2 is the NodeMCU's G
    if ref.startswith('D'):
        return ('pin', ref, next(DIODE_PINS[h] for h in port['port_hints'] if h in DIODE_PINS))
    return ('pin', OFF_BOARD.get(ref, ref), str(port['pin_number']))


pins = set()
for tag, path in (('main', sys.argv[2]), ('display', sys.argv[3])):
    d = json.load(open(path))
    comps = {e['source_component_id']: e['name'] for e in d if e['type'] == 'source_component'}
    ports = {e['source_port_id']: port_key(comps[e['source_component_id']], e)
             for e in d if e['type'] == 'source_port'}
    for t in (e for e in d if e['type'] == 'source_trace'):
        nodes = [ports[p] for p in t['connected_source_port_ids']]
        nodes += [(tag, 'net', n) for n in t['connected_source_net_ids']]
        for n in nodes[1:]:
            union(nodes[0], n)
        pins.update(n for n in nodes if n[0] == 'pin')

got = defaultdict(set)
for key in pins:
    got[find(key)].add(f'{key[1]}.{key[2]}')
got = {frozenset(v) for v in got.values() if len(v) > 1}
want = {frozenset(f'{r}.{n}' for r, n, _ in net['pins'])
        for net in want_doc['nets'] if len(net['pins']) > 1}
missing, extra = want - got, got - want
for m in sorted(missing, key=sorted):
    print('MISSING', sorted(m))
for e in sorted(extra, key=sorted):
    print('EXTRA', sorted(e))
print(f'{len(got)} nets across both boards, {len(want)} expected:',
      'MATCH' if not missing and not extra else 'MISMATCH')
sys.exit(0 if not missing and not extra else 1)
