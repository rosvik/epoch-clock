"""Compute the netlist of a flat KiCad 9/10 schematic without kicad-cli.

Prints every net with its pins, plus dangling pins and unmatched wire ends,
so a wrong pin transform shows up as dangling pins instead of passing silently.
"""
import json, re, sys
from collections import defaultdict

def parse(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]

def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]

def kid(node, name):
    k = kids(node, name)
    return k[0] if k else None

def prop(node, name):
    for p in kids(node, 'property'):
        if p[1] == name:
            return p[2]

R = lambda v: round(float(v), 2)

sch = parse(open(sys.argv[1]).read())
lib = {s[1]: s for s in kids(kid(sch, 'lib_symbols'), 'symbol')}

def lib_pins(lib_id, unit):
    out = []
    sym = lib[lib_id]
    base = lib_id.split(':')[-1]
    for sub in kids(sym, 'symbol'):
        m = re.match(re.escape(base) + r'_(\d+)_(\d+)$', sub[1])
        u, style = int(m.group(1)), int(m.group(2))
        if u not in (0, unit) or style not in (0, 1):
            continue
        for p in kids(sub, 'pin'):
            at = kid(p, 'at')
            out.append(dict(num=kid(p, 'number')[1], name=kid(p, 'name')[1],
                            etype=p[1], x=float(at[1]), y=float(at[2])))
    return out

def place(sx, sy, rot, px, py):
    dx, dy = px, -py                       # library Y is up, sheet Y is down
    for _ in range(int(rot) // 90 % 4):    # each step is 90 degrees counter-clockwise on screen
        dx, dy = dy, -dx
    return R(sx + dx), R(sy + dy)

parts, pins = {}, []                      # pins: (ref, num, name, etype, (x, y))
for s in kids(sch, 'symbol'):
    lib_id = kid(s, 'lib_id')[1]
    at = kid(s, 'at')
    unit = int(kid(s, 'unit')[1]) if kid(s, 'unit') else 1
    ref, val = prop(s, 'Reference'), prop(s, 'Value')
    parts[ref] = dict(lib_id=lib_id, value=val, at=[R(at[1]), R(at[2]), at[3]])
    for p in lib_pins(lib_id, unit):
        pins.append((ref, p['num'], p['name'], p['etype'],
                     place(float(at[1]), float(at[2]), float(at[3]), p['x'], p['y'])))

wires = []
for w in kids(sch, 'wire'):
    pts = kid(w, 'pts')
    a, b = [(R(xy[1]), R(xy[2])) for xy in kids(pts, 'xy')]
    wires.append((a, b))
labels = [(l[1], (R(kid(l, 'at')[1]), R(kid(l, 'at')[2]))) for l in kids(sch, 'label')]
junctions = [(R(kid(j, 'at')[1]), R(kid(j, 'at')[2])) for j in kids(sch, 'junction')]
nocon = {(R(kid(n, 'at')[1]), R(kid(n, 'at')[2])) for n in kids(sch, 'no_connect')}

def on_seg(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) > 1e-3:
        return False
    return min(x1, x2) - 1e-3 <= x <= max(x1, x2) + 1e-3 and min(y1, y2) - 1e-3 <= y <= max(y1, y2) + 1e-3

# Union-find over points.
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    parent[find(a)] = find(b)

wire_ends = defaultdict(int)
for a, b in wires:
    union(('pt', a), ('pt', b))
    wire_ends[a] += 1; wire_ends[b] += 1
# Points that sit on a wire join it: other wire ends, pins, labels, junctions.
attach = [e for w in wires for e in w] + [p[4] for p in pins] + [l[1] for l in labels] + junctions
for p in set(attach):
    for a, b in wires:
        if on_seg(p, a, b):
            union(('pt', p), ('pt', a))
for name, at in labels:
    union(('pt', at), ('label', name))
for ref, num, name, etype, at in pins:
    union(('pin', ref, num), ('pt', at))
    if ref.startswith('#PWR'):
        union(('pt', at), ('label', parts[ref]['value']))

nets = defaultdict(lambda: dict(names=set(), pins=[]))
for ref, num, name, etype, at in pins:
    n = nets[find(('pin', ref, num))]
    if not ref.startswith('#'):
        n['pins'].append((ref, num, name))
for name, at in labels:
    nets[find(('label', name))]['names'].add(name)
for ref in parts:
    if ref.startswith('#PWR'):
        nets[find(('label', parts[ref]['value']))]['names'].add(parts[ref]['value'])

out = []
for k, n in nets.items():
    if not n['pins']:
        continue
    out.append(dict(name=' / '.join(sorted(n['names'])) or None,
                    pins=sorted(n['pins'], key=lambda p: (p[0], int(p[1]) if p[1].isdigit() else p[1]))))
out.sort(key=lambda n: (n['name'] is None, n['name'] or '', n['pins']))

# Diagnostics: pins alone on a net, and wire ends that touch nothing.
singles = [n for n in out if len(n['pins']) == 1]
pin_pts = {p[4] for p in pins}
label_pts = {l[1] for l in labels}
loose = [e for e, c in wire_ends.items() if c == 1 and e not in pin_pts and e not in label_pts
         and e not in nocon and not any(on_seg(e, a, b) for a, b in wires if e not in (a, b))]

json.dump(dict(parts=parts, nets=out, nocon_pins=[(p[0], p[1], p[2]) for p in pins if p[4] in nocon],
               single_pin_nets=singles, loose_wire_ends=loose), sys.stdout, indent=1, ensure_ascii=False)
