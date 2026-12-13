"""Save a board's routed tracks, so later builds lay exactly these instead of routing again.

Reads dist/<board>/circuit.json, as `tsci build` wrote it, and writes routes/<board>.json
in the format of <autoroutingphase pcbTracePaths>, which each board loads.

On the way it:
- drops points that lie on a straight run between their neighbours, which the
  autorouter leaves in by the hundred;
- widens the 5 V and ground tracks to 0.5 mm, as the KiCad boards have them, wherever
  that keeps 0.2 mm from copper of every other net. tscircuit's autorouter gives a net's
  `nominalTraceWidth` only to the short connections it lays straight; the longer ones
  come out at the board's default 0.3 mm. A point is widened only if every segment that
  touches it fits at 0.5 mm, so a segment is wide only where it fits, whichever end its
  width is taken from.

KiCad's design rules check (check.sh) then checks the result.

usage: save_routes.py main|display
"""
import json
import math
import sys
from collections import defaultdict

WIDE_NETS = {'V5', 'USB_5V', 'EXT_5V', 'GND'}
WIDE = 0.5
CLEARANCE = 0.2 + 0.01      # KiCad's default, and a little for rounding
HOLE_CLEARANCE = 0.25 + 0.01
EDGE_CLEARANCE = 0.5 + 0.01

board = sys.argv[1]
d = json.load(open(f'dist/{board}/circuit.json'))
by_id = {}
for e in d:
    for k in ('source_component_id', 'source_port_id', 'pcb_port_id', 'source_net_id'):
        if e['type'] == k[:-3]:
            by_id[e[k]] = e
port_net = {}
for t in (e for e in d if e['type'] == 'source_trace'):
    for p in t['connected_source_port_ids']:
        for n in t['connected_source_net_ids']:
            port_net[p] = by_id[n]['name']
pcb_port_net = {pid: port_net.get(by_id[pid]['source_port_id']) for pid in by_id if pid.startswith('pcb_port')}


# ------------------------------------------------------------------ geometry

def seg_dist(a, b, c, e):
    """Distance between segments ab and ce."""
    def pt_seg(p, s, t):
        dx, dy = t[0] - s[0], t[1] - s[1]
        L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((p[0] - s[0]) * dx + (p[1] - s[1]) * dy) / L))
        return math.hypot(p[0] - s[0] - u * dx, p[1] - s[1] - u * dy)

    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, e, a), cross(c, e, b), cross(a, b, c), cross(a, b, e)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4:
        return 0.0
    return min(pt_seg(a, c, e), pt_seg(b, c, e), pt_seg(c, a, b), pt_seg(e, a, b))


def rotated(cx, cy, w, h, deg):
    th = math.radians(deg)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [(cx + x * math.cos(th) - y * math.sin(th), cy + x * math.sin(th) + y * math.cos(th)) for x, y in pts]


def inside(p, poly):
    s = [((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) for q, r in zip(poly, poly[1:] + poly[:1])]
    return all(v >= 0 for v in s) or all(v <= 0 for v in s)


class Obstacle:
    """A capsule (a segment with a radius) or a convex polygon, on some layers, of one net."""

    def __init__(self, net, layers, clearance, seg=None, r=0.0, poly=None):
        self.net, self.layers, self.clearance, self.seg, self.r, self.poly = net, layers, clearance, seg, r, poly
        pts = poly or list(seg)
        self.box = (min(p[0] for p in pts) - r, min(p[1] for p in pts) - r,
                    max(p[0] for p in pts) + r, max(p[1] for p in pts) + r)

    def dist(self, a, b):
        if self.poly:
            if inside(a, self.poly) or inside(b, self.poly):
                return 0.0
            return min(seg_dist(a, b, p, q) for p, q in zip(self.poly, self.poly[1:] + self.poly[:1]))
        return seg_dist(a, b, *self.seg) - self.r


CELL = 2.0
grid = defaultdict(list)


def cells(box):
    for i in range(math.floor(box[0] / CELL), math.floor(box[2] / CELL) + 1):
        for j in range(math.floor(box[1] / CELL), math.floor(box[3] / CELL) + 1):
            yield i, j


def add(o):
    for c in cells(o.box):
        grid[c].append(o)


BOTH = {'top', 'bottom'}
for e in d:
    t = e['type']
    if t == 'pcb_plated_hole':
        net = pcb_port_net.get(e.get('pcb_port_id'))
        c = (e['x'], e['y'])
        if e['shape'] == 'circle':
            add(Obstacle(net, BOTH, CLEARANCE, seg=(c, c), r=e['outer_diameter'] / 2))
        elif e['shape'] == 'pill':
            w, h = e['outer_width'], e['outer_height']
            if e.get('ccw_rotation', 0) % 180 == 90:
                w, h = h, w
            r = min(w, h) / 2
            dx, dy = (w / 2 - r, 0) if w > h else (0, h / 2 - r)
            add(Obstacle(net, BOTH, CLEARANCE, seg=((c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)), r=r))
        else:  # circular_hole_with_rect_pad
            add(Obstacle(net, BOTH, CLEARANCE,
                         poly=rotated(*c, e['rect_pad_width'], e['rect_pad_height'], e.get('rect_ccw_rotation', 0))))
    elif t == 'pcb_hole':
        c = (e['x'], e['y'])
        add(Obstacle(None, BOTH, HOLE_CLEARANCE, seg=(c, c), r=e['hole_diameter'] / 2))
    elif t == 'pcb_board':
        W, H = e['width'], e['height']
        bx, by = e['center']['x'], e['center']['y']
        box = (bx - W / 2, by - H / 2, bx + W / 2, by + H / 2)


# ------------------------------------------------------------------ the traces

def r4(v):
    return round(v, 4)


def simplify(route):
    """Drop wire points that lie on the straight line between their wire neighbours."""
    out = []
    for p in route:
        if (p['route_type'] == 'wire' and len(out) >= 2 and out[-1]['route_type'] == 'wire'
                and out[-2]['route_type'] == 'wire'
                and out[-1]['layer'] == p['layer'] == out[-2]['layer']
                and out[-1]['width'] == p['width'] == out[-2]['width']
                and seg_dist((out[-1]['x'], out[-1]['y']), (out[-1]['x'], out[-1]['y']),
                             (out[-2]['x'], out[-2]['y']), (p['x'], p['y'])) < 1e-4
                and not out[-1].get('start_pcb_port_id') and not out[-1].get('end_pcb_port_id')):
            out[-1] = p
        else:
            out.append(p)
    return out


traces = []
for t in (e for e in d if e['type'] == 'pcb_trace'):
    pid = next(p[k] for p in t['route'] for k in ('start_pcb_port_id', 'end_pcb_port_id') if p.get(k))
    sp = by_id[by_id[pid]['source_port_id']]
    traces.append({'ref': by_id[sp['source_component_id']]['name'], 'port': sp['name'],
                   'net': port_net.get(sp['source_port_id']), 'route': simplify(t['route'])})


def segments(tr):
    rt = tr['route']
    for i in range(len(rt) - 1):
        p, q = rt[i], rt[i + 1]
        if p['route_type'] == q['route_type'] == 'wire' and p['layer'] == q['layer'] and (p['x'], p['y']) != (q['x'], q['y']):
            yield i, (p['x'], p['y']), (q['x'], q['y']), p['layer'], max(p['width'], q['width'])


seg_obstacles = {}   # (trace index, point index) -> Obstacle, for the segment starting there
for k, tr in enumerate(traces):
    for p in tr['route']:
        if p['route_type'] == 'via':
            c = (p['x'], p['y'])
            add(Obstacle(tr['net'], BOTH, CLEARANCE, seg=(c, c), r=p['via_diameter'] / 2))
    for i, a, b, layer, w in segments(tr):
        o = Obstacle(tr['net'], {layer}, CLEARANCE, seg=(a, b), r=w / 2)
        seg_obstacles[(k, i)] = o
        add(o)


def fits(a, b, layer, net, own):
    half = WIDE / 2
    if (min(a[0], b[0]) - half < box[0] + EDGE_CLEARANCE or max(a[0], b[0]) + half > box[2] - EDGE_CLEARANCE
            or min(a[1], b[1]) - half < box[1] + EDGE_CLEARANCE or max(a[1], b[1]) + half > box[3] - EDGE_CLEARANCE):
        return False
    reach = half + 1.5
    q = (min(a[0], b[0]) - reach, min(a[1], b[1]) - reach, max(a[0], b[0]) + reach, max(a[1], b[1]) + reach)
    seen = set()
    for c in cells(q):
        for o in grid[c]:
            if id(o) in seen or o is own or (o.net is not None and o.net == net) or layer not in o.layers:
                continue
            seen.add(id(o))
            if o.dist(a, b) - half < o.clearance:
                return False
    return True


widened = total = 0
for k, tr in enumerate(traces):
    if tr['net'] not in WIDE_NETS:
        continue
    segs = {i: (a, b, layer) for i, a, b, layer, w in segments(tr)}
    ok = {i: fits(a, b, layer, tr['net'], seg_obstacles[(k, i)]) for i, (a, b, layer) in segs.items()}
    rt = tr['route']
    for i, p in enumerate(rt):
        if p['route_type'] != 'wire':
            continue
        total += 1
        touching = [j for j in (i - 1, i) if j in segs and (j == i or j + 1 == i)]
        if touching and all(ok[j] for j in touching) and p['width'] < WIDE:
            p['width'] = WIDE
            widened += 1
            for j in touching:   # later checks see this segment at its new width
                seg_obstacles[(k, j)].r = WIDE / 2
        elif p['width'] >= WIDE:
            widened += 1


paths = []
for tr in traces:
    route = []
    for p in tr['route']:
        if p['route_type'] == 'wire':
            route.append({'route_type': 'wire', 'x': r4(p['x']), 'y': r4(p['y']), 'width': p['width'], 'layer': p['layer']})
        else:
            route.append({'route_type': 'via', 'x': r4(p['x']), 'y': r4(p['y']),
                          'from_layer': p['from_layer'], 'to_layer': p['to_layer'],
                          'via_diameter': p['via_diameter'], 'via_hole_diameter': p['via_hole_diameter']})
    paths.append({'connection': f".{tr['ref']} > port.{tr['port']}", 'route': route})

with open(f'routes/{board}.json', 'w') as f:
    f.write('[\n' + ',\n'.join(json.dumps(p, separators=(',', ':')) for p in paths) + '\n]\n')
print(f'routes/{board}.json: {len(paths)} traces, '
      f'{sum(p["route_type"] == "via" for t in paths for p in t["route"])} vias, '
      f'{sum(len(t["route"]) for t in paths)} points; '
      f'{widened} of {total} points on 5 V and ground at {WIDE} mm')
