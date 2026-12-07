"""Main board, 99.9 x 79.9 mm: NodeMCU on female headers, 74AHCT125 with pull resistors on
its inputs, both MAX7219s with their resistors and capacitors, two 1-row pin headers (J2,
J3) for Dupont cables to the display board, a second 5 V input (J4) joined to the USB
supply through Schottky diodes D1 and D2 with a bulk capacitor (C6), a header (J5) for
the brightness pot, which mounts off the board, and a female header (J6) for an optional
GPS module, which plugs straight in or hangs on a cable.

usage (KiCad's Python): main_board.py netlist.json SCHEMATIC.net OUT.kicad_pcb
  (SCHEMATIC.net: `kicad-cli sch export netlist --format kicadsexpr` of the board's schematic)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from connectors import J2_PINS, J3_PINS, NODEMCU_PADS, label  # noqa: E402
from parts import MAIN, SYMBOLS, libraries  # noqa: E402
from pcbkit import G, PCB, Router  # noqa: E402
from symlib import Library  # noqa: E402

NETS = json.load(open(sys.argv[1]))
SCH_NET, OUT = sys.argv[2], sys.argv[3]
W, H = 99.9, 79.9          # 0.1 mm under 100 x 80 so JLCPCB's size check stays inside 100 x 100

pcb = PCB(OUT, W, H)
g = lambda n: n * G        # grid units to mm
place = lambda ref, *a, **k: pcb.place(ref, *MAIN[ref], *a, **k)

# ---------------------------------------------------------------- placement
# The NodeMCU stands at the left edge with its USB socket at the top edge, away from the
# display cables at the bottom. Turned 270 degrees, its pads 1-15 run down the left column
# from the USB end and 16-30 down the right one; the antenna end points at J2.
J1_X, J1_Y = g(5), g(17)                    # pad 1, the USB end of the left column
place('J1', J1_X, J1_Y, 270)
U6_X, U6_Y = g(64), g(38)                   # pin 1 of the 74AHCT125 (bottom row; notch left)
place('U6', U6_X, U6_Y, 90)
place('C5', U6_X - g(6), U6_Y - 7.62, 270)
# Pull resistors on U6's inputs, standing below it: R3 (CLK) and R4 (DIN) to GND, R5 (LOAD)
# to 3.3 V, so the MAX7219s see no clock or latch edges while the ESP8266 boots. Pad 1 on top.
for k, ref in enumerate(('R3', 'R4', 'R5')):
    place(ref, U6_X + k * 5.08, U6_Y + g(8), 270)
U1_X, U1_Y = g(57), g(101)                  # pin 1 of each MAX7219 (bottom row; notch left)
U2_X, U2_Y = g(89), g(72)
J_Y = g(117)                                # pin row of J2 and J3
J2_X, J3_X = g(18), g(86)                   # pin 1 of each; the pins run right
place('U1', U1_X, U1_Y, 90)
place('U2', U2_X, U2_Y, 90)
place('J2', J2_X, J_Y, 90)
place('J3', J3_X, J_Y, 90)
# Each MAX7219's resistor and capacitors sit in a row above it, by its V+ and ISET pins (19, 18).
# U2's row is one grid step lower, clear of D2's cathode mark.
for (u_x, u_y, up), (c, cd, r) in (((U1_X, U1_Y, g(22)), ('C1', 'C2', 'R1')), ((U2_X, U2_Y, g(21)), ('C3', 'C4', 'R2'))):
    pass_y = u_y - up
    place(c, u_x + g(1), pass_y)
    place(cd, u_x + 5 * 2.54, pass_y, 180)
    place(r, u_x + 10 * 2.54, pass_y, 180)
# Second 5 V input at the right edge. D1 (J4 -> rail) and D2 (USB VU -> rail): pad 1 is the cathode.
place('J4', g(153), g(36))
place('D1', g(126), g(36))
place('D2', g(126), g(44), 180)
# Bulk capacitor on the 5 V rail, between U6 and the diodes: it supplies the MAX7219s' current
# steps, so the USB cable and the NodeMCU's regulator see a steadier load.
C6_X, C6_Y = g(96), g(35)                   # + pad; the body's centre is 1.75 mm to the right
place('C6', C6_X, C6_Y)
# Brightness pot header under J4: pins 1-3 go to pot pins 1-3 (GND, wiper, 3.3 V).
J5_Y = g(53)
place('J5', g(153), J5_Y)
# GPS module socket in the same column. The GY-GPS6MV2's own male pins plug in, top to
# bottom VCC, RX, TX, GND, and the module (26.3 x 35.3 mm, measured; pins assumed centred on
# a short edge) lies over the board to the left. J6 sits midway between the Dupont plugs on J5
# and on J3, so the module clears both by about 3.4 mm. It passes over most of U2's
# lower pin row and the right end of U1.
J6_Y = g(83)
GPS_W, GPS_H = 35.3, 26.3
GPS_EDGE = 2.0              # pin row to the module's edge: an estimate, not measured
place('J6', g(153), J6_Y)
# The top-left corner is under the NodeMCU's USB end, so that hole moves right along the top edge.
for i, (x, y) in enumerate(((37.5, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4))):
    place(f'H{i + 1}', x, y)

# ---------------------------------------------------------------- nets
inv = {n: ('J2', p) for p, n in J2_PINS.items()}
inv.update({n: ('J3', p) for p, n in J3_PINS.items()})
expected = {}
for n in NETS['nets']:
    name, pins = n['name'], n['pins']
    keep = []
    for ref, num, _ in pins:
        if ref in ('U3', 'U4', 'U5'):
            continue
        if ref == 'J1':
            keep += [('J1', p) for p in NODEMCU_PADS[num]]
        elif ref == 'RV1':
            keep.append(('J5', num))                # the pot plugs into J5, pin for pin
        elif ref == 'U7':
            keep.append(('J6', num))                # so does the GPS module into J6
        else:
            keep.append((ref, num))
    if name in inv:
        keep.append(inv[name])
    if len(keep) > 1:
        pcb.connect(name, *keep)
        expected[name] = sorted(f'{r}.{p}' for r, p in keep)

# ---------------------------------------------------------------- silkscreen
for ref, x, y in (('U1', U1_X + 13.97, U1_Y - 3.81), ('U2', U2_X + 13.97, U2_Y - 3.81), ('U6', U6_X + 7.62, U6_Y - 3.81)):
    pcb.ref_at(ref, x, y, size=1.2)
pcb.ref_at('C5', U6_X - g(6) - 2.4, U6_Y - 7.62 + 2.5, rot=90)
pcb.text('EPOCH CLOCK', 78, 9, 2.0, bold=True)
pcb.text('main board v1', 78, 12.5, 1.2)
pcb.text('NodeMCU + 74AHCT125 + 2x MAX7219', 78, 15.5, 1.0)
pcb.text('5 V: NodeMCU USB or J4', 78, 18, 1.0)
pcb.text('+5V', g(153) - 3.3, g(36), 1.0)
pcb.text('GND', g(153) - 3.3, g(40), 1.0)
pcb.text('5V ONLY', g(153) - 1.4, g(40) + 2.6, 1.0, bold=True)
pcb.ref_at('D2', g(126) - 10.16 - 2.8, g(44))           # left of D2: below it is R2
pcb.ref_at('C6', C6_X + 1.75, C6_Y + 5.3)                # below C6: above it is the title text
pcb.ref_at('J4', g(153), g(36) - 2.4)
pcb.ref_at('J5', g(153), J5_Y - 2.4)
for k, lab in enumerate(('GND', 'POT', '3V3')):
    pcb.text(lab, g(153) - 3.3, J5_Y + k * 2.54, 1.0)
pcb.text('brightness', g(153) - 3.0, J5_Y + 3 * 2.54, 1.0)
pcb.ref_at('J6', g(153), J6_Y - 2.4)
for k, lab in enumerate(('VCC', 'RX', 'TX', 'GND')):
    pcb.text(lab, g(153) - 3.3, J6_Y + k * 2.54, 1.0)
pcb.text('GPS', g(153) - 3.0, J6_Y + 4 * 2.54, 1.0)
# Where the module lies, on the fabrication layer only: it isn't in the Gerbers.
gx1, gyc = g(153) + GPS_EDGE, J6_Y + 1.5 * 2.54
gx0, gy0, gy1 = gx1 - GPS_W, gyc - GPS_H / 2, gyc + GPS_H / 2
for a, b in (((gx0, gy0), (gx1, gy0)), ((gx1, gy0), (gx1, gy1)), ((gx1, gy1), (gx0, gy1)), ((gx0, gy1), (gx0, gy0))):
    pcb.silk_line(*a, *b, layer=pcbnew.F_Fab, width=0.12)
pcb.text('GPS module (U7) above the board', (gx0 + gx1) / 2, gy0 + 1.5, 1.0, layer=pcbnew.F_Fab)
# Dupont plugs have no key, so every cable pin is named, with the cable's name below.
for ref, pins, x1 in (('J2', J2_PINS, J2_X), ('J3', J3_PINS, J3_X)):
    pcb.pin_labels(ref, {str(p): label(n) for p, n in pins.items()}, J_Y - 1.5)
    pcb.fps[ref].Reference().SetVisible(False)
    pcb.text(f'{ref}: cable to display {ref}', x1 + (len(pins) - 1) * 1.27, J_Y + 2.7, 1.0)
pcb.text('JLCJLCJLCJLC', 80, 30, 1.0, layer=pcbnew.B_SilkS)

# ---------------------------------------------------------------- routing
# Under the ESP-12E module's antenna end, between the header rows: no copper.
ANTENNA = (J1_X + 1.8, J1_Y + 38.7, J1_X + 26.1, J1_Y + 48.4)
router = Router(pcb, {'sig': 0.3, 'pwr': 0.5}, keepouts=[ANTENNA])


def hpwl(net):
    ps = router.netpads[net]
    xs, ys = [p['c'][0] for p in ps], [p['c'][1] for p in ps]
    return max(xs) - min(xs) + max(ys) - min(ys)


signals = sorted((n for n in router.netpads if n not in ('+5V', 'GND')), key=hpwl)
POWER = ('+5V', 'USB_5V', 'EXT_5V')
signals = [n for n in signals if n not in POWER]
# GND goes last, but every GND pad must get a track: the copper fill alone can reach a pad
# through a single thermal spoke, too thin for a MAX7219's ground pins. If GND can't reach
# them all, route_all tries again with GND earlier in the order.
plan = [(n, 'pwr', False) for n in POWER] + [(n, 'sig', False) for n in signals] + [('GND', 'pwr', False)]
ok, _ = router.route_all(plan)
if not ok:
    sys.exit('routing failed')
print('stitching vias:', router.stitch('GND', pitch=12))
router.emit()
pcb.ground_zone('GND', pcbnew.F_Cu)
pcb.ground_zone('GND', pcbnew.B_Cu)
pcb.keepout(ANTENNA, 'ESP-12E antenna')
pcb.link_schematic(SCH_NET)
lib = Library()
pcb.name_unconnected(lambda ref, num: lib.pin_name(SYMBOLS[ref], num))   # after routing: these pads take no tracks
pcb.save(libraries(MAIN),
         rules='(rule "GND pads also have a track"\n  (condition "A.NetName == \'GND\'")\n  (constraint min_resolved_spokes 1))\n')
print('tracks', len(router.tracks), 'vias', len(router.vias), 'nets', len(expected))
