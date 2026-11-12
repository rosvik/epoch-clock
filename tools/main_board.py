"""Main board, 99.9 x 79.9 mm: NodeMCU on female headers, 74AHCT125, both MAX7219s with
their resistors and capacitors, two 1-row pin headers (J2, J3) for Dupont cables to the
display board, a second 5 V input (J4) joined to the USB supply through Schottky
diodes D1 and D2, a header (J5) for the brightness pot, which mounts off the board, and
a female header (J6) for an optional GPS module, which plugs straight in or hangs on a cable.

usage (KiCad's Python): main_board.py netlist.json OUT.kicad_pcb
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from connectors import J2_PINS, J3_PINS, NODEMCU_PADS, label  # noqa: E402
from pcbkit import G, PCB, Router  # noqa: E402

NETS = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
W, H = 99.9, 79.9          # 0.1 mm under 100 x 80 so JLCPCB's size check stays inside 100 x 100

pcb = PCB(OUT, W, H)
g = lambda n: n * G        # grid units to mm

# ---------------------------------------------------------------- placement
U1_X, U2_X, U_Y = g(18), g(79), g(101)      # pin 1 of each MAX7219 (bottom row; notch left)
J_Y = g(117)                                # pin row of J2 and J3
J2_X, J3_X = U1_X, g(86)                    # pin 1 of each; the pins run right
pcb.place('J1', 'epoch-clock', 'NodeMCU_LoLin_V3', 'NodeMCU LoLin V3', g(17), g(49))
pcb.place('U6', 'Package_DIP', 'DIP-14_W7.62mm_Socket_LongPads', '74AHCT125', g(25), g(69), 90)
pcb.place('C5', 'Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF', g(19), g(57), 270)
pcb.place('U1', 'Package_DIP', 'DIP-24_W7.62mm_Socket_LongPads', 'MAX7219', U1_X, U_Y, 90)
pcb.place('U2', 'Package_DIP', 'DIP-24_W7.62mm_Socket_LongPads', 'MAX7219', U2_X, U_Y, 90)
pcb.place('J2', 'Connector_PinHeader_2.54mm', 'PinHeader_1x16_P2.54mm_Vertical', 'to display J2', J2_X, J_Y, 90)
pcb.place('J3', 'Connector_PinHeader_2.54mm', 'PinHeader_1x10_P2.54mm_Vertical', 'to display J3', J3_X, J_Y, 90)
PASS_Y = g(79)
pcb.place('R1', 'Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '18k', U1_X + 10 * 2.54, PASS_Y, 180)
pcb.place('C2', 'Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF', U1_X + 5 * 2.54, PASS_Y, 180)
pcb.place('C1', 'Capacitor_THT', 'CP_Radial_D5.0mm_P2.00mm', '10uF', g(19), PASS_Y)
pcb.place('R2', 'Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '18k', U2_X + 10 * 2.54, PASS_Y, 180)
pcb.place('C4', 'Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF', U2_X + 5 * 2.54, PASS_Y, 180)
pcb.place('C3', 'Capacitor_THT', 'CP_Radial_D5.0mm_P2.00mm', '10uF', g(80), PASS_Y)
# The top-left corner is under the NodeMCU, so that hole moves down below it.
# Second 5 V input at the right edge. D1 (J4 -> rail) and D2 (USB VU -> rail): pad 1 is the cathode.
pcb.place('J4', 'Connector_PinHeader_2.54mm', 'PinHeader_1x02_P2.54mm_Vertical', '5V in', g(153), g(36))
pcb.place('D1', 'Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal', '1N5817', g(126), g(36))
pcb.place('D2', 'Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal', '1N5817', g(126), g(44), 180)
# Brightness pot header under J4: pins 1-3 go to pot pins 1-3 (GND, wiper, 3.3 V).
J5_Y = g(53)
pcb.place('J5', 'Connector_PinHeader_2.54mm', 'PinHeader_1x03_P2.54mm_Vertical', 'brightness pot', g(153), J5_Y)
# GPS module socket in the same column. The GY-GPS6MV2's own male pins plug in, top to
# bottom VCC, RX, TX, GND, and the module (26.3 x 35.3 mm, measured; pins assumed centred on
# a short edge) lies over the board to the left. J6 sits midway between the Dupont plugs on J5
# and on J3, so the module clears both by about 3.4 mm. It passes over R2 and the right half
# of U2, and its far edge ends at C4.
J6_Y = g(83)
GPS_W, GPS_H = 35.3, 26.3
GPS_EDGE = 2.0              # pin row to the module's edge: an estimate, not measured
pcb.place('J6', 'Connector_PinSocket_2.54mm', 'PinSocket_1x04_P2.54mm_Vertical', 'GPS module', g(153), J6_Y)
for i, (x, y) in enumerate(((4, 37.5), (W - 4, 4), (4, H - 4), (W - 4, H - 4))):
    pcb.place(f'H{i + 1}', 'MountingHole', 'MountingHole_3.2mm_M3', 'M3', x, y)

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
for ref, x, y in (('U1', U1_X + 13.97, U_Y - 3.81), ('U2', U2_X + 13.97, U_Y - 3.81), ('U6', g(25) + 7.62, g(69) - 3.81)):
    pcb.ref_at(ref, x, y, size=1.2)
pcb.ref_at('C5', g(19) - 2.4, g(57) + 2.5, rot=90)
pcb.text('EPOCH CLOCK', 78, 9, 2.0, bold=True)
pcb.text('main board v1', 78, 12.5, 1.2)
pcb.text('NodeMCU + 74AHCT125 + 2x MAX7219', 78, 15.5, 1.0)
pcb.text('5 V: NodeMCU USB or J4', 78, 18, 1.0)
pcb.text('+5V', g(153) - 3.3, g(36), 1.0)
pcb.text('GND', g(153) - 3.3, g(40), 1.0)
pcb.text('5V ONLY', g(153) - 1.4, g(40) + 2.6, 1.0, bold=True)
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
ANTENNA = (49.5, 5.0, 59.2, 29.3)          # under the ESP-12E module's antenna end: no copper
router = Router(pcb, {'sig': 0.3, 'pwr': 0.5}, keepouts=[ANTENNA])


def hpwl(net):
    ps = router.netpads[net]
    xs, ys = [p['c'][0] for p in ps], [p['c'][1] for p in ps]
    return max(xs) - min(xs) + max(ys) - min(ys)


signals = sorted((n for n in router.netpads if n not in ('+5V', 'GND')), key=hpwl)
POWER = ('+5V', 'USB_5V', 'EXT_5V')
signals = [n for n in signals if n not in POWER]
plan = [(n, 'pwr', False) for n in POWER] + [(n, 'sig', False) for n in signals] + [('GND', 'pwr', True)]
ok, partial = router.route_all(plan)
if not ok:
    sys.exit('routing failed')
print('GND pads left to the copper fill:', [f"{p['ref']}.{p['num']}" for p in partial.get('GND', [])])
print('stitching vias:', router.stitch('GND', pitch=12))
router.emit()
pcb.ground_zone('GND', pcbnew.F_Cu)
pcb.ground_zone('GND', pcbnew.B_Cu)
pcb.keepout(ANTENNA, 'ESP-12E antenna')
pcb.save({'Capacitor_THT', 'Connector_PinHeader_2.54mm', 'Connector_PinSocket_2.54mm', 'Diode_THT', 'MountingHole', 'Package_DIP',
          'Resistor_THT'},
         rules='(rule "GND pads also have a track"\n  (condition "A.NetName == \'GND\'")\n  (constraint min_resolved_spokes 1))\n')
print('tracks', len(router.tracks), 'vias', len(router.vias), 'nets', len(expected))
