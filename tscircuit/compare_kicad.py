"""Compare a tscircuit board with the KiCad board it re-creates, pad by pad.

For every pad of the KiCad board it finds the tscircuit plated hole of the same part at
the same place (within 0.01 mm), and checks its drill, its copper size and its net. It
checks the mounting holes and the board size the same way, then lists the routing
problems tscircuit recorded: ports its tracks don't reach, and its own design-rule
errors.

Net names that tscircuit can't take are renamed in the .tsx files: +5V is V5, 3V3 is V3_3.

usage (KiCad's Python, from the repository root):
  compare_kicad.py pcb/main/epoch-clock-main.kicad_pcb tscircuit/dist/main/circuit.json
"""
import json
import sys
from collections import Counter

import pcbnew

KICAD_NAMES = {'V5': '+5V', 'V3_3': '3V3'}
TOL = 0.01
# What tscircuit records about routed copper: any of these is a failure.
ROUTING_ERRORS = ('pcb_port_not_connected_error', 'pcb_trace_error', 'pcb_via_clearance_error',
                  'pcb_trace_missing_error', 'pcb_autorouting_error', 'pcb_placement_error',
                  'pcb_component_outside_board_error', 'pcb_footprint_overlap_error')

board = pcbnew.LoadBoard(sys.argv[1])
cj = json.load(open(sys.argv[2]))
mm = pcbnew.ToMM
by = lambda t: [e for e in cj if e['type'] == t]
problems = []

# KiCad's outline is drawn with a 0.05 mm line, so the board edge is its centre line.
edges = board.GetBoardEdgesBoundingBox()
w = mm(edges.GetWidth()) - 0.05
h = mm(edges.GetHeight()) - 0.05
ox, oy = mm(edges.GetLeft()) + 0.025, mm(edges.GetTop()) + 0.025
pb = by('pcb_board')[0]
if abs(pb['width'] - w) > TOL or abs(pb['height'] - h) > TOL:
    problems.append(f"board is {pb['width']} x {pb['height']} mm, KiCad's {w:.2f} x {h:.2f}")


def kicad_xy(x, y):
    """tscircuit coordinates (centre origin, y up) to KiCad's (page origin, y down)."""
    return round(x + w / 2 + ox, 3), round(h / 2 - y + oy, 3)


# tscircuit's side: each plated hole with its part and net.
names = {e['source_component_id']: e['name'] for e in by('source_component')}
pcomp = {e['pcb_component_id']: names[e['source_component_id']] for e in by('pcb_component')}
pports = {e['pcb_port_id']: e for e in by('pcb_port')}
sports = {e['source_port_id']: e for e in by('source_port')}
net_of_key = {e['subcircuit_connectivity_map_key']: e['name'] for e in by('source_net')
              if e.get('subcircuit_connectivity_map_key')}


def ts_net(hole):
    sp = sports[pports[hole['pcb_port_id']]['source_port_id']]
    name = net_of_key.get(sp.get('subcircuit_connectivity_map_key'), '')
    return KICAD_NAMES.get(name, name)


def ts_copper(hole):
    if 'outer_diameter' in hole:
        return hole['outer_diameter'], hole['outer_diameter']
    if 'rect_pad_width' in hole:
        return hole['rect_pad_width'], hole['rect_pad_height']
    return hole['outer_width'], hole['outer_height']


holes = {}
for e in by('pcb_plated_hole'):
    holes.setdefault(pcomp[e['pcb_component_id']], []).append(e)

def kicad_net(pad):
    """KiCad gives each unconnected pad a net of its own, named unconnected-(...)."""
    n = pad.GetNetname()
    return '' if n.startswith('unconnected-') else n


# KiCad's side, pad by pad.
checked = 0
seen = set()
nets = Counter()
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith('H'):
        continue
    for pad in fp.Pads():
        p = pad.GetPosition()
        kx, ky = mm(p.x), mm(p.y)
        where = f'{ref} pad {pad.GetNumber()}'
        match = [e for e in holes.get(ref, []) if max(abs(a - b) for a, b in zip(kicad_xy(e['x'], e['y']), (kx, ky))) < TOL]
        if len(match) != 1:
            problems.append(f'{where} at ({kx:.3f}, {ky:.3f}): {len(match)} tscircuit holes there')
            continue
        e = match[0]
        seen.add(e['pcb_plated_hole_id'])
        checked += 1
        drill = e.get('hole_diameter') or e['hole_width']
        if abs(drill - mm(pad.GetDrillSizeX())) > TOL:
            problems.append(f"{where}: drill {drill} mm, KiCad's {mm(pad.GetDrillSizeX())}")
        size = sorted((mm(pad.GetSizeX()), mm(pad.GetSizeY())))
        if max(abs(a - b) for a, b in zip(sorted(ts_copper(e)), size)) > TOL:
            problems.append(f'{where}: copper {ts_copper(e)} mm, KiCad\'s {size}')
        if ts_net(e) != kicad_net(pad):
            problems.append(f"{where}: net {ts_net(e) or '(none)'}, KiCad's {kicad_net(pad) or '(none)'}")
        nets[kicad_net(pad)] += 1

for e in by('pcb_plated_hole'):
    if e['pcb_plated_hole_id'] not in seen:
        problems.append(f"{pcomp[e['pcb_component_id']]}: extra tscircuit hole at {kicad_xy(e['x'], e['y'])}")

# Mounting holes.
ts_holes = sorted(kicad_xy(e['x'], e['y']) for e in by('pcb_hole'))
kc_holes = sorted((round(mm(fp.GetPosition().x), 3), round(mm(fp.GetPosition().y), 3))
                  for fp in board.GetFootprints() if fp.GetReference().startswith('H'))
if len(ts_holes) != len(kc_holes) or any(max(abs(a - b) for a, b in zip(t, k)) > TOL for t, k in zip(ts_holes, kc_holes)):
    problems.append(f'mounting holes at {ts_holes}, KiCad\'s at {kc_holes}')

routing = Counter(e['type'] for e in cj if e['type'] in ROUTING_ERRORS)
for e in cj:
    if e['type'] in ROUTING_ERRORS:
        problems.append(f"{e['type']}: {e.get('message', '')}")

print(f"{checked} pads on {len(nets) - ('' in nets)} nets and {len(kc_holes)} mounting holes compared with "
      f"{sys.argv[1].split('/')[-1]}")
print(f"tscircuit routing: {len(by('pcb_trace'))} traces, {len(by('pcb_via'))} vias; "
      f"KiCad: {sum(t.GetClass() == 'PCB_TRACK' for t in board.GetTracks())} track segments, "
      f"{sum(t.GetClass() == 'PCB_VIA' for t in board.GetTracks())} vias")
if problems:
    print(f'{len(problems)} differences:')
    for p in problems:
        print('  ' + p)
    sys.exit(1)
print('pads, drills, nets, mounting holes and board size all match; no routing errors')
