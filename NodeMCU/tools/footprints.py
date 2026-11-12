"""Write the two footprints KiCad's library lacks into pcb/epoch-clock.pretty.

NodeMCU_LoLin_V3: the NodeMCU on two 1x15 female headers, rows 27.94 mm (1.1 in)
apart, seen from the top with USB pointing left (-x). Pad 1 is the bottom row's
left pin; pads 1-15 run left to right along the bottom row, 16-30 along the top.

Display_5261AS: XLITX 5261AS, 0.56 in two-digit display, 10-pin version, seen
from the front. Body 25.0 x 19.0 mm, pin rows 15.24 mm apart, 2.54 mm pitch
(xlitx.com/datasheet/5261AS.pdf). Bottom row pins 1-5 left to right, top row
pins 10-6 left to right.

usage: footprints.py OUT_DIR.pretty
"""
import os
import sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

NODEMCU_LEFT = ['3V', 'G', 'TX', 'RX', 'D8', 'D7', 'D6', 'D5', 'G', '3V', 'D4', 'D3', 'D2', 'D1', 'D0']
NODEMCU_RIGHT = ['VIN', 'G', 'RST', 'EN', '3V', 'G', 'SK', 'SD', 'SC', 'S1', 'S2', 'S3', 'VU', 'G', 'A0']
ROW = 27.94          # 1.1 in between the header rows
FIRST_PIN = 10.5     # USB end of the NodeMCU board to the first pin (measured from a photo, about +-1 mm)
NB_LEN, NB_W = 58.0, 31.0


def f(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def stroke(w):
    return f'(stroke (width {f(w)}) (type solid))'


def line(x1, y1, x2, y2, layer, w):
    return f'\t(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) {stroke(w)} (layer "{layer}"))'


def rect(x1, y1, x2, y2, layer, w):
    return f'\t(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) {stroke(w)} (fill no) (layer "{layer}"))'


def text(kind, s, x, y, layer, size=1.0, thick=0.15, rot=0, hide=False, justify=None):
    head = f'(property "{kind}" "{s}"' if kind in ('Reference', 'Value') else f'(fp_text user "{s}"'
    j = f' (justify {justify})' if justify else ''
    h = ' (hide yes)' if hide else ''
    return (f'\t{head} (at {f(x)} {f(y)} {f(rot)}) (layer "{layer}"){h} '
            f'(effects (font (size {f(size)} {f(size)}) (thickness {f(thick)})){j}))')


def pad(num, x, y, shape, size, drill):
    return (f'\t(pad "{num}" thru_hole {shape} (at {f(x)} {f(y)}) (size {f(size)} {f(size)}) (drill {f(drill)}) '
            f'(layers "*.Cu" "*.Mask") (remove_unused_layers no))')


def write(name, descr, tags, body):
    s = '\n'.join([f'(footprint "{name}"', '\t(version 20260206)', '\t(generator "epoch-clock")',
                   '\t(layer "F.Cu")', f'\t(descr "{descr}")', f'\t(tags "{tags}")'] + body + ['\t(attr through_hole)', ')', ''])
    open(os.path.join(OUT, name + '.kicad_mod'), 'w').write(s)


# ---------------------------------------------------------------- NodeMCU
x0, x1 = -FIRST_PIN, -FIRST_PIN + NB_LEN          # USB end, antenna end
y0, y1 = -ROW - (NB_W - ROW) / 2, (NB_W - ROW) / 2
body = [text('Reference', 'REF**', 18, -19.5, 'F.SilkS', 1.2, 0.18),
        text('Value', 'NodeMCU_LoLin_V3', 18, -8.5, 'F.Fab')]
body.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
# Silk outline on three sides; the USB end sits at the main board's edge.
for a, b in (((x0 + 1.0, y0 - 0.12), (x1 + 0.12, y0 - 0.12)), ((x1 + 0.12, y0 - 0.12), (x1 + 0.12, y1 + 0.12)),
             ((x1 + 0.12, y1 + 0.12), (x0 + 1.0, y1 + 0.12))):
    body.append(line(*a, *b, 'F.SilkS', 0.12))
body.append(rect(x0 - 1.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, 'F.CrtYd', 0.05))
# Female header strips.
for yy in (0, -ROW):
    body.append(rect(-1.27, yy - 1.27, 14 * 2.54 + 1.27, yy + 1.27, 'F.SilkS', 0.12))
# Micro-USB socket, which overhangs the board end by about 1 mm.
body.append(rect(x0 + 1.0, -ROW / 2 - 4.0, x0 + 5.0, -ROW / 2 + 4.0, 'F.SilkS', 0.12))
body.append(text('', 'USB', x0 + 3.0, -ROW / 2, 'F.SilkS', 1.0, 0.15, 90))
# Antenna end: no copper under it on the main board.
body.append(text('', 'ANTENNA', x1 - 4.5, -ROW / 2, 'F.SilkS', 1.0, 0.15, 90))
for i, (lo, hi) in enumerate(zip(NODEMCU_LEFT, NODEMCU_RIGHT)):
    x = i * 2.54
    body.append(pad(i + 1, x, 0, 'rect' if i == 0 else 'circle', 1.7, 1.0))
    body.append(pad(i + 16, x, -ROW, 'circle', 1.7, 1.0))
    body.append(text('', lo, x, -2.6, 'F.SilkS', 1.0, 0.15, 90, justify='left'))
    body.append(text('', hi, x, -ROW + 2.6, 'F.SilkS', 1.0, 0.15, 90, justify='right'))
write('NodeMCU_LoLin_V3',
      'NodeMCU LoLin V3 (ESP-12E, CH340) on two 1x15 female headers, rows 27.94 mm apart, USB toward -x',
      'NodeMCU ESP8266 LoLin', body)

# ---------------------------------------------------------------- 5261AS
cx, cy = 2 * 2.54, -15.24 / 2
bx0, bx1, by0, by1 = cx - 12.5, cx + 12.5, cy - 9.5, cy + 9.5
body = [text('Reference', 'REF**', cx, by0 - 1.5, 'F.SilkS'),
        text('Value', 'Display_5261AS', cx, cy, 'F.Fab')]
body.append(rect(bx0, by0, bx1, by1, 'F.Fab', 0.1))
body.append(rect(bx0 - 0.12, by0 - 0.12, bx1 + 0.12, by1 + 0.12, 'F.SilkS', 0.12))
# Courtyard only 0.1 mm out: the displays sit 0.3-0.5 mm apart to keep the digit pitch at 12.7 mm.
body.append(rect(bx0 - 0.1, by0 - 0.1, bx1 + 0.1, by1 + 0.1, 'F.CrtYd', 0.05))
body.append(line(-1.2, by1 + 0.5, 1.2, by1 + 0.5, 'F.SilkS', 0.2))       # pin 1 mark below the body
for i in range(5):
    body.append(pad(i + 1, i * 2.54, 0, 'rect' if i == 0 else 'circle', 1.5, 1.0))
    body.append(pad(10 - i, i * 2.54, -15.24, 'circle', 1.5, 1.0))
write('Display_5261AS', 'XLITX 5261AS 0.56 inch 2-digit 7-segment, common cathode, 10 pins, 15.24 mm row spacing',
      '7 segment display 2 digit', body)
print('wrote', sorted(os.listdir(OUT)))
