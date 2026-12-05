"""Display board, 141 x 32 mm: the 5261AS (U5) and two 5641AS (U3, U4) in one row on the
front, and the two 1-row pin headers for the Dupont cables on the back, below the
displays, so their solder joints aren't hidden under a display.

Display centres are 38.1 and 50.8 mm apart, so all ten digits sit 12.7 mm apart.

usage (KiCad's Python): display_board.py netlist.json SCHEMATIC.net OUT.kicad_pcb
  (SCHEMATIC.net: `kicad-cli sch export netlist --format kicadsexpr` of the board's schematic)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from connectors import J2_PINS, J3_PINS, label  # noqa: E402
from parts import DISPLAY, SYMBOLS, libraries  # noqa: E402
from pcbkit import G, PCB, Router  # noqa: E402
from symlib import Library  # noqa: E402

NETS = json.load(open(sys.argv[1]))
SCH_NET, OUT = sys.argv[2], sys.argv[3]
W, H = 141.4, 32.0

pcb = PCB(OUT, W, H)
g = lambda n: n * G
place = lambda ref, *a, **k: pcb.place(ref, *DISPLAY[ref], *a, **k)

ROW = g(30)                      # bottom pin row of every display
C5 = g(31)                       # centre of U5 (5261AS)
C3, C4 = C5 + 38.1, C5 + 88.9    # centres of U3 and U4 (5641AS)
place('U5', C5 - 5.08, ROW)
place('U3', C3 - 6.35, ROW, 90)
place('U4', C4 - 6.35, ROW, 90)
J_Y = g(41)                      # pin row; flipped to the back, pin 1 at the right end seen from the front
J3_X = g(53)                     # pin 1; pin 10 stays clear of the corner hole
J2_X = (C3 + C4) / 2 + 7.5 * 2.54
place('J3', J3_X, J_Y, 90, back=True)
place('J2', J2_X, J_Y, 90, back=True)
for i, (x, y) in enumerate(((3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5))):
    place(f'H{i + 1}', x, y)

inv = {n: ('J2', p) for p, n in J2_PINS.items()}
inv.update({n: ('J3', p) for p, n in J3_PINS.items()})
expected = {}
for n in NETS['nets']:
    disp = [(r, num) for r, num, _ in n['pins'] if r in ('U3', 'U4', 'U5')]
    if disp:
        pins = disp + [inv[n['name']]]
        pcb.connect(n['name'], *pins)
        expected[n['name']] = sorted(f'{r}.{p}' for r, p in pins)

# Silkscreen.
for ref, x in (('U5', 10.0), ('U3', C3), ('U4', C4)):
    pcb.ref_at(ref, x, ROW + 3.6, size=1.0)
pcb.text('EPOCH CLOCK display board v1', W / 2 - 2, H - 1.6, 1.0)
# Back: every cable pin named, as on the main board, with the cable's name below.
for ref, pins, x1 in (('J3', J3_PINS, J3_X), ('J2', J2_PINS, J2_X)):
    pcb.pin_labels(ref, {str(p): label(n) for p, n in pins.items()}, J_Y - 1.5, layer=pcbnew.B_SilkS)
    pcb.fps[ref].Reference().SetVisible(False)
    pcb.text(f'{ref}: cable from main {ref}', x1 - (len(pins) - 1) * 1.27, J_Y + 2.7, 1.0, layer=pcbnew.B_SilkS)
pcb.text('JLCJLCJLCJLC', 49, J_Y, 1.0, layer=pcbnew.B_SilkS)
pcb.text('EPOCH CLOCK display board v1', 40, ROW - 7.6, 1.2, layer=pcbnew.B_SilkS)
pcb.text('displays on the other side', 40, ROW - 5.6, 1.0, layer=pcbnew.B_SilkS)

router = Router(pcb, {'sig': 0.3})


def hpwl(net):
    ps = router.netpads[net]
    xs, ys = [p['c'][0] for p in ps], [p['c'][1] for p in ps]
    return max(xs) - min(xs) + max(ys) - min(ys)


plan = [(n, 'sig', False) for n in sorted(router.netpads, key=hpwl)]
ok, partial = router.route_all(plan)
if not ok:
    sys.exit('routing failed')
router.emit()
pcb.link_schematic(SCH_NET)
lib = Library()
pcb.name_unconnected(lambda ref, num: lib.pin_name(SYMBOLS[ref], num))   # after routing: these pads take no tracks
pcb.save(libraries(DISPLAY))
print('tracks', len(router.tracks), 'vias', len(router.vias), 'nets', len(expected))
