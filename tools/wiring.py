"""Draw the Epoch Clock wiring diagram as SVG.

Every wire is routed from layout rules below. Before writing, the script rebuilds
connectivity from the drawn wires alone and fails unless it equals the netlist.

usage: wiring.py netlist.json out.svg [--optimize]
"""
import itertools, json, random, sys
from collections import defaultdict

NETS = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
OPTIMIZE = '--optimize' in sys.argv

# ---------------------------------------------------------------- geometry
LANE = 13                      # spacing between parallel wires
CH_P, CH_PAD, CH_W, STUB = 26, 16, 150, 18
CH_Y0 = 580
CH_H = 2 * CH_PAD + 12 * CH_P
DY0, DH, DSTUB = 262, 170, 14
TOP_PIN_Y = DY0 - DSTUB        # tip of a display's top-row pins
BOT_PIN_Y = DY0 + DH + DSTUB   # tip of a display's bottom-row pins


def top_level(i):              # i = 0 is the track nearest the displays
    return TOP_PIN_Y - 14 - LANE * i


def bot_level(i):
    return BOT_PIN_Y + 14 + LANE * i


def chip_pin_y(k):
    slot = k - 1 if k <= 12 else 24 - k
    return CH_Y0 + CH_PAD + CH_P / 2 + slot * CH_P


U2_X0, U1_X0 = 150, 649
U5_X0, U5_W = 110, 190
U3_X0, U4_X0, D4_W = 584, 904, 300
RC_X0 = 1224                   # first lane of the right channel
BUS_Y0 = 1031                  # top bus line level with U6 pin 3
LEGEND_X = 1480
TITLE_Y = 112
U6_X0, U6_Y0, U6_W = 1040, 950, 120
NB_X0, NB_Y0, NB_W = 1528, 668, 220   # NodeMCU board
LANE_X = 1360                          # the 3.3 V lanes left of the GPS module count back from here
GPS_W = 72                             # GPS module board
NB_P, NB_PIN0, NB_BOT = 22, 62, 84     # header pitch, first pin below the top edge, space below the last pin
UNDER_Y0 = 1186                        # routes under U6 and the board
NOTES_Y = 1424
W, H = 1918, 1550

MAX_NAMES = {1: 'DIN', 2: 'DIG0', 3: 'DIG4', 4: 'GND', 5: 'DIG6', 6: 'DIG2', 7: 'DIG3', 8: 'DIG7',
             9: 'GND', 10: 'DIG5', 11: 'DIG1', 12: 'LOAD', 13: 'CLK', 14: 'SEG A', 15: 'SEG F',
             16: 'SEG B', 17: 'SEG G', 18: 'ISET', 19: 'V+', 20: 'SEG C', 21: 'SEG E', 22: 'SEG DP',
             23: 'SEG D', 24: 'DOUT'}
# Front view, left to right.
D5641_TOP = [12, 11, 10, 9, 8, 7]
D5641_BOT = [1, 2, 3, 4, 5, 6]
D5641_NAMES = {1: 'e', 2: 'd', 3: 'DP', 4: 'c', 5: 'g', 6: 'CC4', 7: 'b', 8: 'CC3', 9: 'CC2', 10: 'f',
               11: 'a', 12: 'CC1'}
D5261_TOP = [10, 9, 8, 7, 6]
D5261_BOT = [1, 2, 3, 4, 5]
D5261_NAMES = {1: 'c', 2: 'DP', 3: 'e', 4: 'd', 5: 'g', 6: 'f', 7: 'CC2', 8: 'CC1', 9: 'b', 10: 'a'}

SEG_PIN = {'A': 14, 'B': 16, 'C': 20, 'D': 23, 'E': 21, 'F': 15, 'G': 17, 'DP': 22}
DIG_PIN = {0: 2, 1: 11, 2: 6, 3: 7, 4: 3, 5: 10, 6: 5, 7: 8}
SEG_5641 = {'A': 11, 'B': 7, 'C': 4, 'D': 2, 'E': 1, 'F': 10, 'G': 5, 'DP': 3}
SEG_5261 = {'A': 10, 'B': 9, 'C': 1, 'D': 4, 'E': 3, 'F': 6, 'G': 5, 'DP': 2}
# Which display common each digit line drives: (display, pin).
U1_DIGITS = {7: ('U3', 12), 6: ('U3', 9), 5: ('U3', 8), 4: ('U3', 6),
             3: ('U4', 12), 2: ('U4', 9), 1: ('U4', 8), 0: ('U4', 6)}
U2_DIGITS = {1: ('U5', 8), 0: ('U5', 7)}

U6_NAMES = {1: '1OE', 2: '1A', 3: '1Y', 4: '2OE', 5: '2A', 6: '2Y', 7: 'GND',
            8: '3Y', 9: '3A', 10: '3OE', 11: '4Y', 12: '4A', 13: '4OE', 14: 'VCC'}
# NodeMCU headers seen from the component side with USB at the top, top to bottom.
NB_LEFT = ['3V', 'G', 'TX', 'RX', 'D8', 'D7', 'D6', 'D5', 'G', '3V', 'D4', 'D3', 'D2', 'D1', 'D0']
NB_RIGHT = ['VIN', 'G', 'RST', 'EN', '3V', 'G', 'SK', 'SD', 'SC', 'S1', 'S2', 'S3', 'VU', 'G', 'A0']
NB_USED = {('L', 5): 'D7', ('L', 6): 'D6', ('L', 7): 'D5', ('L', 9): '3V', ('L', 12): 'D2', ('L', 13): 'D1',
           ('R', 0): 'VIN', ('R', 12): 'VU', ('R', 13): 'G', ('R', 14): 'A0', ('L', 0): '3V', ('L', 1): 'G'}
# The NodeMCU joins its 3V pins, and its G pins, on the board itself. A second pin with a name
# already drawn gets the key NAME@SIDEi, and counts as the same pin when checking the netlist.
ALIAS = '@'

# ---------------------------------------------------------------- colours
C = dict(bg='#fbfaf6', ink='#1c2026', muted='#68707c', faint='#c9ced6', panel='#f1efe8',
         chip='#2a2e35', chip_edge='#14171b', chip_text='#f2f4f7', chip_num='#9aa3ae',
         disp='#15171b', seg_off='#3a1714', disp_text='#e9ecef', disp_num='#8d96a1',
         lead='#8e959e', board='#1d5a5c', header='#16191d',
         v5='#d22b2b', gnd='#23272e', seg='#2563c9', dig='#16884a', din='#e07400',
         clk='#7b3fc4', load='#c42a7c', iset='#9a5a12', pot='#0e7c86', gps='#6f7f00')


POWER = ('+5V', 'USB_5V', 'EXT_5V')


def net_color(net):
    if net in POWER + ('3V3',): return C['v5']
    if net == 'POT': return C['pot']
    if net.startswith('GPS_'): return C['gps']
    if net == 'GND': return C['gnd']
    if 'SEG' in net: return C['seg']
    if 'DIG' in net: return C['dig']
    if 'DIN' in net: return C['din']
    if net.startswith('CLK'): return C['clk']
    if net.startswith('LOAD'): return C['load']
    if 'ISET' in net: return C['iset']
    raise ValueError(net)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ---------------------------------------------------------------- parts
class Sheet:
    def __init__(self):
        self.pins = {}          # (ref, num) -> (x, y) of the stub tip
        self.bodies = []        # (x0, y0, x1, y1, ref) that wires must not enter
        self.parts = []         # svg strings drawn under the wires
        self.titles = []        # (x, title, subtitle) for each display, drawn above the top tracks
        self.wires = []         # (net, [(x, y), ...])
        self.nc = set()

    def wire(self, net, *pts):
        pts = [(float(x), float(y)) for x, y in pts]
        clean = [pts[0]]
        for p in pts[1:]:
            if p != clean[-1]:
                clean.append(p)
        self.wires.append((net, clean))


def text(x, y, s, size=11, fill=None, anchor='start', weight=None, family='mono', extra=''):
    fam = {'mono': 'var-mono', 'sans': 'var-sans'}[family]
    w = f' font-weight="{weight}"' if weight else ''
    return (f'<text x="{x:g}" y="{y:g}" class="{fam}" font-size="{size}" fill="{fill or C["ink"]}" '
            f'text-anchor="{anchor}"{w}{extra}>{esc(s)}</text>')


def dip24(sh, ref, x0, title, sub, nc=()):
    y0, x1, y1 = CH_Y0, x0 + CH_W, CH_Y0 + CH_H
    p = sh.parts
    labels = []
    for k in range(1, 25):
        y = chip_pin_y(k)
        if k <= 12:
            tip = (x0 - STUB, y)
            p.append(f'<line x1="{x0 - STUB}" y1="{y}" x2="{x0}" y2="{y}" class="pinstub"/>')
            labels.append(text(x0 + 9, y + 4, str(k), 10, C['chip_num']))
            labels.append(text(x0 + 29, y + 4, MAX_NAMES[k], 11, C['chip_text']))
        else:
            tip = (x1 + STUB, y)
            p.append(f'<line x1="{x1}" y1="{y}" x2="{x1 + STUB}" y2="{y}" class="pinstub"/>')
            labels.append(text(x1 - 9, y + 4, str(k), 10, C['chip_num'], 'end'))
            labels.append(text(x1 - 29, y + 4, MAX_NAMES[k], 11, C['chip_text'], 'end'))
        sh.pins[(ref, str(k))] = tip
        if k in nc:
            sh.nc.add((ref, str(k)))
    p.append(f'<rect x="{x0}" y="{y0}" width="{CH_W}" height="{CH_H}" rx="5" fill="{C["chip"]}" '
             f'stroke="{C["chip_edge"]}" stroke-width="1.5"/>')
    p.extend(labels)
    cx = x0 + CH_W / 2
    p.append(f'<path d="M{cx - 11},{y0} a11,11 0 0 0 22,0" fill="{C["bg"]}" stroke="{C["chip_edge"]}" stroke-width="1.5"/>')
    p.append(f'<circle cx="{x0 + 12}" cy="{y0 + 12}" r="3.2" fill="{C["chip_num"]}"/>')
    p.append(text(x0, y0 - 26, title, 15, C['ink'], 'start', '700', 'sans'))
    p.append(text(x0, y0 - 10, sub, 11, C['muted'], 'start', None, 'sans'))
    sh.bodies.append((x0, y0, x1, y1, ref))


def seven_seg(cx, cy, w, h, t, fill):
    L, R, T, B, M = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, cy
    v = h / 2 - 1.5 * t
    rects = [(L + t, T, w - 2 * t, t), (R - t, T + t, t, v), (R - t, M + t / 2, t, v),
             (L + t, B - t, w - 2 * t, t), (L, M + t / 2, t, v), (L, T + t, t, v), (L + t, M - t / 2, w - 2 * t, t)]
    out = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{ww:.1f}" height="{hh:.1f}" rx="{t / 2:.1f}" fill="{fill}"/>'
           for x, y, ww, hh in rects]
    out.append(f'<circle cx="{R + t * 1.3:.1f}" cy="{B - t / 2:.1f}" r="{t / 2 + 0.6:.1f}" fill="{fill}"/>')
    return out


def display(sh, ref, x0, w, top, bot, names, places, title, sub):
    y0, x1, y1 = DY0, x0 + w, DY0 + DH
    p = sh.parts
    n = len(top)
    pitch = 36 if n == 5 else 44
    first = x0 + (w - pitch * (n - 1)) / 2
    xs = [first + i * pitch for i in range(n)]
    for i, (tn, bn) in enumerate(zip(top, bot)):
        x = xs[i]
        p.append(f'<line x1="{x}" y1="{y0 - DSTUB}" x2="{x}" y2="{y0}" class="pinstub"/>')
        p.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y1 + DSTUB}" class="pinstub"/>')
        sh.pins[(ref, str(tn))] = (x, y0 - DSTUB)
        sh.pins[(ref, str(bn))] = (x, y1 + DSTUB)
    p.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{DH}" rx="4" fill="{C["disp"]}" stroke="#000" stroke-width="1"/>')
    for i, (tn, bn) in enumerate(zip(top, bot)):
        x = xs[i]
        p.append(text(x, y0 + 14, str(tn), 10, C['disp_num'], 'middle'))
        p.append(text(x, y0 + 28, names[tn], 11, C['disp_text'], 'middle'))
        p.append(text(x, y1 - 20, names[bn], 11, C['disp_text'], 'middle'))
        p.append(text(x, y1 - 7, str(bn), 10, C['disp_num'], 'middle'))
    nd = len(places)
    for i, (place, drv) in enumerate(places):
        cx = x0 + w * (i + 0.5) / nd - 3
        p.extend(seven_seg(cx, y0 + 76, 30, 52, 6, C['seg_off']))
        p.append(text(cx + 3, y0 + 124, place, 11, C['disp_text'], 'middle', None, 'sans'))
        p.append(text(cx + 3, y0 + 137, drv, 9.5, C['disp_num'], 'middle'))
    sh.bodies.append((x0, y0, x1, y1, ref))
    sh.titles.append((x0, title, sub))
    return xs


R18K = ['#7a4a1d', '#8a8f96', '#f07c1e']     # brown grey orange
R10K = ['#7a4a1d', '#1f1f1f', '#f07c1e']     # brown black orange
R330 = ['#f07c1e', '#f07c1e', '#7a4a1d']     # orange orange brown


def resistor(sh, ref, x, ytop, ybot, label, value, bands=R18K):
    """Vertical resistor; pin 2 at the top, pin 1 at the bottom (R1.1 is the +5V end)."""
    p = sh.parts
    by0, by1 = (ytop + ybot) / 2 - 17, (ytop + ybot) / 2 + 17
    p.append(f'<line x1="{x}" y1="{ytop}" x2="{x}" y2="{ybot}" stroke="{C["lead"]}" stroke-width="1.6"/>')
    p.append(f'<rect x="{x - 6}" y="{by0}" width="12" height="{by1 - by0}" rx="5" fill="#e6d2a6" stroke="#a88e5c" stroke-width="1"/>')
    for i, col in enumerate(bands):
        p.append(f'<rect x="{x - 6}" y="{by0 + 6 + i * 6}" width="12" height="3.4" fill="{col}"/>')
    p.append(f'<rect x="{x - 6}" y="{by1 - 8}" width="12" height="3.4" fill="#c8a43a"/>')
    p.append(text(x + 11, by0 + 12, label, 11, C['ink'], 'start', '700', 'sans'))
    p.append(text(x + 11, by0 + 26, value, 11, C['muted'], 'start', None, 'sans'))
    sh.pins[(ref, '2')] = (x, ytop)
    sh.pins[(ref, '1')] = (x, ybot)
    sh.bodies.append((x - 6, by0, x + 6, by1, ref))


def elcap(sh, ref, x, ytop, ybot, label, value):
    """Vertical electrolytic; + (pin 1) at the top."""
    p = sh.parts
    by0, by1 = (ytop + ybot) / 2 - 16, (ytop + ybot) / 2 + 16
    p.append(f'<line x1="{x}" y1="{ytop}" x2="{x}" y2="{ybot}" stroke="{C["lead"]}" stroke-width="1.6"/>')
    p.append(f'<rect x="{x - 9}" y="{by0}" width="18" height="{by1 - by0}" rx="3" fill="#24418f" stroke="#162a5e" stroke-width="1"/>')
    p.append(f'<rect x="{x - 9}" y="{by1 - 9}" width="18" height="9" rx="0" fill="#c9d3ea"/>')
    p.append(text(x, by1 - 1.5, '−', 10, '#24418f', 'middle', '700'))
    p.append(text(x - 12, by0 + 2, '+', 12, C['v5'], 'end', '700'))
    p.append(text(x + 13, by0 + 12, label, 11, C['ink'], 'start', '700', 'sans'))
    p.append(text(x + 13, by0 + 26, value, 11, C['muted'], 'start', None, 'sans'))
    sh.pins[(ref, '1')] = (x, ytop)
    sh.pins[(ref, '2')] = (x, ybot)
    sh.bodies.append((x - 9, by0, x + 9, by1, ref))


def cercap(sh, ref, x, ytop, ybot, label, value):
    p = sh.parts
    cy = (ytop + ybot) / 2
    p.append(f'<line x1="{x}" y1="{ytop}" x2="{x}" y2="{ybot}" stroke="{C["lead"]}" stroke-width="1.6"/>')
    p.append(f'<rect x="{x - 10}" y="{cy - 10}" width="20" height="20" rx="9" fill="#e3a83a" stroke="#a8761c" stroke-width="1"/>')
    p.append(text(x, cy + 3.5, '104', 8, '#5a3d08', 'middle', '700'))
    p.append(text(x + 14, cy - 3, label, 11, C['ink'], 'start', '700', 'sans'))
    p.append(text(x + 14, cy + 11, value, 11, C['muted'], 'start', None, 'sans'))
    sh.pins[(ref, '1')] = (x, ytop)
    sh.pins[(ref, '2')] = (x, ybot)
    sh.bodies.append((x - 10, cy - 10, x + 10, cy + 10, ref))


def diode(sh, ref, x, ya, yk, label, value):
    """Vertical axial diode: pin 2 (anode) at ya, pin 1 (cathode, the banded end) at yk."""
    p = sh.parts
    cy = (ya + yk) / 2
    by0, by1 = cy - 15, cy + 15
    p.append(f'<line x1="{x}" y1="{min(ya, yk)}" x2="{x}" y2="{max(ya, yk)}" stroke="{C["lead"]}" stroke-width="1.6"/>')
    p.append(f'<rect x="{x - 6}" y="{by0}" width="12" height="30" rx="3" fill="#26292e" stroke="#111" stroke-width="1"/>')
    band = by1 - 8 if yk > ya else by0 + 4
    p.append(f'<rect x="{x - 6}" y="{band}" width="12" height="4" fill="#c9ced6"/>')
    p.append(text(x + 11, cy - 3, label, 11, C['ink'], 'start', '700', 'sans'))
    p.append(text(x + 11, cy + 11, value, 11, C['muted'], 'start', None, 'sans'))
    sh.pins[(ref, '1')] = (x, yk)
    sh.pins[(ref, '2')] = (x, ya)
    sh.bodies.append((x - 6, by0, x + 6, by1, ref))


def header2(sh, ref, pins, ytip, title, sub):
    """Two-pin header seen from above, leads pointing up; pins = [(num, label, x), ...]."""
    p = sh.parts
    xs = [x for _, _, x in pins]
    x0, x1, by0 = min(xs) - 12, max(xs) + 12, ytip + 14
    for num, lab, x in pins:
        p.append(f'<line x1="{x}" y1="{ytip}" x2="{x}" y2="{by0}" class="pinstub"/>')
        sh.pins[(ref, num)] = (x, ytip)
    p.append(f'<rect x="{x0}" y="{by0}" width="{x1 - x0}" height="24" rx="2" fill="{C["header"]}"/>')
    for num, lab, x in pins:
        p.append(text(x, by0 + 16, lab, 9, '#f2f4f7', 'middle', '700'))
    p.append(text(x0 - 10, by0 + 9, title, 13, C['ink'], 'end', '700', 'sans'))
    p.append(text(x0 - 10, by0 + 23, sub, 11, C['muted'], 'end', None, 'sans'))
    sh.bodies.append((x0, by0, x1, by0 + 24, ref))


def pot(sh, ref, xw, ytip, title, sub):
    """Potentiometer, leads pointing up: pin 3 left, wiper (2) at xw, pin 1 right."""
    p = sh.parts
    by0, by1 = ytip + 12, ytip + 40
    x0, x1 = xw - 22, xw + 22
    for num, x in (('3', xw - 14), ('2', xw), ('1', xw + 14)):
        p.append(f'<line x1="{x}" y1="{ytip}" x2="{x}" y2="{by0}" class="pinstub"/>')
        sh.pins[(ref, num)] = (x, ytip)
    p.append(f'<rect x="{x0}" y="{by0}" width="{x1 - x0}" height="{by1 - by0}" rx="3" fill="#3b6fa8" stroke="#24476e" stroke-width="1"/>')
    p.append(f'<circle cx="{xw}" cy="{by0 + 14}" r="8" fill="#d9dce0" stroke="#7d848c" stroke-width="1"/>')
    p.append(f'<line x1="{xw}" y1="{by0 + 14}" x2="{xw + 5}" y2="{by0 + 8}" stroke="#2b2f35" stroke-width="2" stroke-linecap="round"/>')
    for num, x in (('3', xw - 14), ('1', xw + 14)):
        p.append(text(x, by1 - 4, num, 8.5, '#f2f4f7', 'middle', '700'))
    p.append(text(x0 - 10, by0 + 11, title, 13, C['ink'], 'end', '700', 'sans'))
    p.append(text(x0 - 10, by0 + 25, sub, 11, C['muted'], 'end', None, 'sans'))
    sh.bodies.append((x0, by0, x1, by1, ref))


def gps(sh, ref, xtip, pins, title, sub):
    """GPS module from above with its header on the right-hand edge, leads pointing right,
    as it lies when plugged into J6. pins = [(num, label, y), ...] top to bottom."""
    p = sh.parts
    x1 = xtip - 12
    x0 = x1 - GPS_W
    y0, y1 = pins[0][2] - 18, pins[-1][2] + 18
    for num, lab, y in pins:
        p.append(f'<line x1="{x1}" y1="{y}" x2="{xtip}" y2="{y}" class="pinstub"/>')
        sh.pins[(ref, num)] = (xtip, y)
    p.append(f'<rect x="{x0}" y="{y0}" width="{GPS_W}" height="{y1 - y0}" rx="3" fill="#2f5f8f" stroke="#1f4266" stroke-width="1"/>')
    p.append(f'<rect x="{x1 - 13}" y="{y0 + 6}" width="9" height="{y1 - y0 - 12}" rx="1.5" fill="{C["header"]}"/>')
    for num, lab, y in pins:
        p.append(text(x1 - 17, y + 3.5, lab, 9, '#f2f4f7', 'end', '700'))
    cy = (y0 + y1) / 2
    p.append(f'<rect x="{x0 + 6}" y="{cy - 15}" width="28" height="30" rx="2" fill="#c3c8cf" stroke="#7d848c" stroke-width="1"/>')
    p.append(text(x0 + 20, cy + 3, 'NEO-6M', 6.5, '#3b4048', 'middle', '700', 'sans'))
    p.append(text(x0, y1 + 17, title, 13, C['ink'], 'start', '700', 'sans'))
    p.append(text(x0, y1 + 31, sub, 11, C['muted'], 'start', None, 'sans'))
    sh.bodies.append((x0, y0, x1, y1, ref))


def u6_pin_y(k):
    slot = k - 1 if k <= 7 else 14 - k
    return U6_Y0 + CH_PAD + CH_P / 2 + slot * CH_P


def pin_name_svg(x, y, name, anchor):
    """Chip pin name; an OE suffix gets an overbar because it is active low."""
    body = esc(name)
    if name.endswith('OE'):
        body = f'{esc(name[:-2])}<tspan text-decoration="overline">OE</tspan>'
    return (f'<text x="{x:g}" y="{y:g}" class="var-mono" font-size="11" fill="{C["chip_text"]}" '
            f'text-anchor="{anchor}">{body}</text>')


def dip14(sh, ref, x0, title, sub, nc=()):
    y0, x1 = U6_Y0, x0 + U6_W
    h = 2 * CH_PAD + 7 * CH_P
    p = sh.parts
    labels = []
    for k in range(1, 15):
        y = u6_pin_y(k)
        if k <= 7:
            tip = (x0 - STUB, y)
            p.append(f'<line x1="{x0 - STUB}" y1="{y}" x2="{x0}" y2="{y}" class="pinstub"/>')
            labels.append(text(x0 + 9, y + 4, str(k), 10, C['chip_num']))
            labels.append(pin_name_svg(x0 + 27, y + 4, U6_NAMES[k], 'start'))
        else:
            tip = (x1 + STUB, y)
            p.append(f'<line x1="{x1}" y1="{y}" x2="{x1 + STUB}" y2="{y}" class="pinstub"/>')
            labels.append(text(x1 - 9, y + 4, str(k), 10, C['chip_num'], 'end'))
            labels.append(pin_name_svg(x1 - 27, y + 4, U6_NAMES[k], 'end'))
        sh.pins[(ref, str(k))] = tip
        if k in nc:
            sh.nc.add((ref, str(k)))
    p.append(f'<rect x="{x0}" y="{y0}" width="{U6_W}" height="{h}" rx="5" fill="{C["chip"]}" '
             f'stroke="{C["chip_edge"]}" stroke-width="1.5"/>')
    p.extend(labels)
    cx = x0 + U6_W / 2
    p.append(f'<path d="M{cx - 10},{y0} a10,10 0 0 0 20,0" fill="{C["bg"]}" stroke="{C["chip_edge"]}" stroke-width="1.5"/>')
    p.append(f'<circle cx="{x0 + 12}" cy="{y0 + 12}" r="3.2" fill="{C["chip_num"]}"/>')
    p.append(text(x0, y0 - 26, title, 15, C['ink'], 'start', '700', 'sans'))
    p.append(text(x0, y0 - 10, sub, 11, C['muted'], 'start', None, 'sans'))
    sh.bodies.append((x0, y0, x1, y0 + h, ref))


def nb_pin_y(i):
    return NB_Y0 + NB_PIN0 + i * NB_P


def nodemcu(sh, x0, y0):
    """J1: the NodeMCU from the component side, USB at the top. Only used pins get leads."""
    w = NB_W
    y1 = nb_pin_y(14) + NB_BOT
    p = sh.parts
    for (side, i), name in NB_USED.items():
        y = nb_pin_y(i)
        key = ('J1', name) if ('J1', name) not in sh.pins else ('J1', f'{name}{ALIAS}{side}{i}')
        if side == 'L':
            p.append(f'<line x1="{x0 - STUB}" y1="{y}" x2="{x0}" y2="{y}" class="pinstub"/>')
            sh.pins[key] = (x0 - STUB, y)
        else:
            p.append(f'<line x1="{x0 + w}" y1="{y}" x2="{x0 + w + STUB}" y2="{y}" class="pinstub"/>')
            sh.pins[key] = (x0 + w + STUB, y)
    p.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{y1 - y0}" rx="9" fill="#1f2227" stroke="#0b0d10" stroke-width="1.5"/>')
    for hx, hy in ((x0 + 15, y0 + 15), (x0 + w - 15, y0 + 15), (x0 + 15, y1 - 15), (x0 + w - 15, y1 - 15)):
        p.append(f'<circle cx="{hx}" cy="{hy}" r="7" fill="{C["bg"]}" stroke="#a7adb5" stroke-width="2"/>')
    cx = x0 + w / 2
    # USB socket, buttons and USB-serial chip at the top.
    p.append(f'<rect x="{cx - 21}" y="{y0 - 7}" width="42" height="28" rx="3" fill="#c3c8cf" stroke="#7d848c" stroke-width="1"/>')
    p.append(text(cx, y0 + 34, 'micro-USB', 9, '#9aa3ae', 'middle', None, 'sans'))
    for bx, label in ((cx - 58, 'FLASH'), (cx + 58, 'RST')):
        p.append(f'<rect x="{bx - 9}" y="{y0 + 8}" width="18" height="18" rx="2" fill="#d9dce0" stroke="#7d848c"/>')
        p.append(f'<circle cx="{bx}" cy="{y0 + 17}" r="5" fill="#2b2f35"/>')
        p.append(text(bx, y0 + 38, label, 8.5, '#9aa3ae', 'middle', None, 'sans'))
    p.append(f'<rect x="{cx - 34}" y="{y0 + 62}" width="68" height="26" rx="2" fill="#121417"/>')
    p.append(text(cx, y0 + 79, 'CH340', 9, '#8d96a1', 'middle'))
    # ESP-12E module and its antenna at the bottom.
    my0 = nb_pin_y(9) - 6
    p.append(f'<rect x="{cx - 52}" y="{my0}" width="104" height="{y1 - 34 - my0}" rx="3" fill="#b6bcc4" stroke="#868d96" stroke-width="1"/>')
    p.append(text(cx, my0 + 40, 'ESP-12E', 13, '#3b4048', 'middle', '700', 'sans'))
    p.append(text(cx, my0 + 56, 'ESP8266', 10, '#4b525b', 'middle', None, 'sans'))
    ay = y1 - 22
    p.append(f'<path d="M{cx - 44},{ay} h10 v-8 h12 v8 h12 v-8 h12 v8 h12 v-8 h12 v8 h12" fill="none" stroke="#c9a227" stroke-width="2.4"/>')
    # Header pads and silkscreen labels.
    for side, names, px, anchor, lx in (('L', NB_LEFT, x0 + 14, 'start', x0 + 26),
                                         ('R', NB_RIGHT, x0 + w - 14, 'end', x0 + w - 26)):
        for i, name in enumerate(names):
            y = nb_pin_y(i)
            used = (side, i) in NB_USED
            p.append(f'<circle cx="{px}" cy="{y}" r="6" fill="#c9a227" stroke="#8a6d12" stroke-width="1"/>')
            p.append(f'<circle cx="{px}" cy="{y}" r="2.4" fill="#1f2227"/>')
            p.append(text(lx, y + 4, name, 11 if used else 10, '#ffffff' if used else '#7f8893', anchor,
                          '700' if used else None))
    p.append(f'<text x="{x0}" y="{y0 - 30}" class="var-sans" font-size="15" fill="{C["ink"]}">'
             f'<tspan font-weight="700">J1 · NodeMCU</tspan>'
             f'<tspan fill="{C["muted"]}" font-size="12" dx="10">ESP-12E, CH340</tspan></text>')
    p.append(text(x0, y0 - 14, 'Seen from the top, USB up', 11, C['muted'], 'start', None, 'sans'))
    sh.bodies.append((x0, y0, x0 + w, y1, 'J1'))
    return y1


# ---------------------------------------------------------------- layout and routing
DEFAULT = dict(
    # Tracks above U5, listed from nearest the display upward.
    t1=['U2_SEG_F', 'U2_DIG0', 'U2_DIG1', 'U2_SEG_B', 'U2_SEG_A'],
    # Tracks above U3 and U4.
    t2=['U1_SEG_B', 'U1_SEG_F', 'U1_SEG_A', 'U1_DIG7', 'U1_DIG6', 'U1_DIG5', 'U1_DIG3', 'U1_DIG2', 'U1_DIG1'],
    # Tracks below U5, from nearest the display downward.
    b1=['U2_SEG_G', 'U2_SEG_D', 'U2_SEG_E', 'U2_SEG_DP', 'U2_SEG_C'],
    # Tracks below U3 and U4.
    b2=['U1_SEG_G', 'U1_SEG_C', 'U1_SEG_DP', 'U1_SEG_D', 'U1_SEG_E', 'U1_DIG4', 'U1_DIG0'],
    # U2 right side, upward lanes from the chip outward.
    u2r=['U2_SEG_D', 'U2_SEG_DP', 'U2_SEG_E', 'U2_SEG_C', 'U2_SEG_G', 'U2_SEG_B', 'U2_SEG_F', 'U2_SEG_A'],
    # U1 left side, upward lanes from far left to nearest the chip; the last two serve the bottom row.
    lc=['U1_DIG1', 'U1_DIG2', 'U1_DIG3', 'U1_DIG5', 'U1_DIG6', 'U1_DIG7', 'U1_DIG4', 'U1_DIG0'],
    # Right channel, inner lane to outer lane.
    rc=['U1_SEG_E', 'U1_SEG_D', 'U1_SEG_DP', 'U1_SEG_C', 'U1_SEG_G', 'U1_SEG_B', 'U1_SEG_F', 'U1_SEG_A'],
    # Bus below the chips, top to bottom.
    bus=['LOAD', 'DIN', 'CLK', '+5V', 'GND', 'U2_DIN'],
    # Lanes left of U6, from the chip outward.
    u6l=['IN_D6', 'GND', 'IN_D7', 'OUT_DIN', 'UP_CLK', 'UP_5V', 'OUT_LOAD'],
    # Lanes right of U6 (after C5), from the chip outward.
    u6r=['GND', '+5V'],
    # Routes under U6, from shallow to deep.
    under=['CLK', 'GND', '+5V'],
)


def build(cfg):
    sh = Sheet()
    nc_u2 = [int(p[1]) for p in NETS['nocon_pins'] if p[0] == 'U2']

    # Parts.
    xs5 = display(sh, 'U5', U5_X0, U5_W, D5261_TOP, D5261_BOT, D5261_NAMES,
                  [('10⁹', 'B·DIG1'), ('10⁸', 'B·DIG0')], 'U5 · 5261AS', 'places 10⁹–10⁸')
    display(sh, 'U3', U3_X0, D4_W, D5641_TOP, D5641_BOT, D5641_NAMES,
            [('10⁷', 'A·DIG7'), ('10⁶', 'A·DIG6'), ('10⁵', 'A·DIG5'), ('10⁴', 'A·DIG4')], 'U3 · 5641AS', 'places 10⁷–10⁴')
    display(sh, 'U4', U4_X0, D4_W, D5641_TOP, D5641_BOT, D5641_NAMES,
            [('10³', 'A·DIG3'), ('10²', 'A·DIG2'), ('10¹', 'A·DIG1'), ('10⁰', 'A·DIG0')], 'U4 · 5641AS', 'places 10³–10⁰')
    dip24(sh, 'U2', U2_X0, 'U2 · MAX7219 B', 'device 1 · drives U5', nc=nc_u2)
    dip24(sh, 'U1', U1_X0, 'U1 · MAX7219 A', 'device 0 · drives U3, U4')
    P = sh.pins
    pin = lambda ref, n: P[(ref, str(n))]

    # Lane x positions.
    u2_left_tip = U2_X0 - STUB
    u2l = {'LOAD': u2_left_tip - 12, 'GND': u2_left_tip - 12 - LANE, 'U2_DIG0': u2_left_tip - 12 - 2 * LANE,
           'U2_DIG1': u2_left_tip - 12 - 3 * LANE, 'U2_DIN': u2_left_tip - 12 - 4 * LANE}
    u2_right_tip = U2_X0 + CH_W + STUB
    u2_clk, u2_v5, u2_iset = u2_right_tip + 12, u2_right_tip + 28, u2_right_tip + 48
    u2r = {n: u2_iset + 16 + i * LANE for i, n in enumerate(cfg['u2r'])}
    u1_din = max(u2r.values()) + 16
    lc = {n: u1_din + LANE * (i + 1) for i, n in enumerate(cfg['lc'])}
    u1_gnd = max(lc.values()) + LANE
    u1_load = u1_gnd + LANE
    assert u1_load + 12 <= U1_X0 - STUB, (u1_load, U1_X0 - STUB)
    u1_right_tip = U1_X0 + CH_W + STUB
    u1_clk, u1_v5, u1_iset, u1_dout = u1_right_tip + 12, u1_right_tip + 28, u1_right_tip + 48, u1_right_tip + 104
    rc = {n: RC_X0 + i * LANE for i, n in enumerate(cfg['rc'])}

    t1 = {n: top_level(i) for i, n in enumerate(cfg['t1'])}
    t2 = {n: top_level(i) for i, n in enumerate(cfg['t2'])}
    b1 = {n: bot_level(i) for i, n in enumerate(cfg['b1'])}
    b2 = {n: bot_level(i) for i, n in enumerate(cfg['b2'])}
    bus = {n: BUS_Y0 + i * 14 for i, n in enumerate(cfg['bus'])}

    # U2 segment lines to U5. Top-row segments (a, b, f) climb past U5's right edge.
    for s, n5 in SEG_5261.items():
        net = f'U2_SEG_{s}'
        a = pin('U2', SEG_PIN[s])
        b = pin('U5', n5)
        lx = u2r[net]
        if net in t1:
            sh.wire(net, a, (lx, a[1]), (lx, t1[net]), (b[0], t1[net]), b)
        else:
            sh.wire(net, a, (lx, a[1]), (lx, b1[net]), (b[0], b1[net]), b)

    # U2 digit lines to U5, up the far left.
    for d, (ref, n) in U2_DIGITS.items():
        net = f'U2_DIG{d}'
        a, b = pin('U2', DIG_PIN[d]), pin(ref, n)
        lx = u2l[net]
        sh.wire(net, a, (lx, a[1]), (lx, t1[net]), (b[0], t1[net]), b)

    # U1 segment lines: out to the right channel, then to both 5641AS displays.
    for s in SEG_PIN:
        net = f'U1_SEG_{s}'
        a = pin('U1', SEG_PIN[s])
        p3, p4 = pin('U3', SEG_5641[s]), pin('U4', SEG_5641[s])
        lx = rc[net]
        y = t2[net] if net in t2 else b2[net]
        sh.wire(net, a, (lx, a[1]), (lx, y), (p3[0], y), p3)
        sh.wire(net, (p4[0], y), p4)

    # U1 digit lines, up the channel between U5 and U3.
    for d, (ref, n) in U1_DIGITS.items():
        net = f'U1_DIG{d}'
        a, b = pin('U1', DIG_PIN[d]), pin(ref, n)
        lx = lc[net]
        y = t2[net] if net in t2 else b2[net]
        sh.wire(net, a, (lx, a[1]), (lx, y), (b[0], y), b)

    # ---- Controller: NodeMCU (J1) -> 74AHCT125 (U6) -> bus.
    dip14(sh, 'U6', U6_X0, 'U6 · 74AHCT125', '3.3 V → 5 V buffer', nc=[11])
    nodemcu(sh, NB_X0, NB_Y0)
    j = lambda nm: P[('J1', nm)]
    u = lambda k: pin('U6', k)
    xl = U6_X0 - STUB
    xr = U6_X0 + U6_W + STUB
    l6 = {n: xl - 10 - i * LANE for i, n in enumerate(cfg['u6l'])}
    assert min(l6.values()) >= u1_dout + 12, (min(l6.values()), u1_dout)
    under = {n: UNDER_Y0 + i * 14 for i, n in enumerate(cfg['under'])}

    # 3.3 V inputs. D7 and D6 pass over U6 to its left side; D5 enters on the right.
    yt7, yt6 = U6_Y0 - 66, U6_Y0 - 53
    xbl = NB_X0 - STUB
    sh.wire('DIN_3V3', j('D7'), (LANE_X - 46, j('D7')[1]), (LANE_X - 46, yt7), (l6['IN_D7'], yt7), (l6['IN_D7'], u(5)[1]), u(5))
    sh.wire('LOAD_3V3', j('D6'), (LANE_X - 33, j('D6')[1]), (LANE_X - 33, yt6), (l6['IN_D6'], yt6), (l6['IN_D6'], u(2)[1]), u(2))
    sh.wire('CLK_3V3', j('D5'), (LANE_X - 20, j('D5')[1]), (LANE_X - 20, u(9)[1]), u(9))
    # Pull resistors above those lines, fed from the NodeMCU's top 3V and G pins: R5 holds D6
    # (LOAD) high, R4 and R3 hold D7 (DIN) and D5 (CLK) low while the ESP8266 boots.
    v3, gt = j(f'3V{ALIAS}L0'), j(f'G{ALIAS}L1')
    rx = {'R5': LANE_X + 12, 'R3': LANE_X + 64, 'R4': LANE_X + 116}
    r_top, r_bot = gt[1] + 22, j('D7')[1] - 10
    for ref, net, pin_name in (('R5', 'LOAD_3V3', 'D6'), ('R3', 'CLK_3V3', 'D5'), ('R4', 'DIN_3V3', 'D7')):
        resistor(sh, ref, rx[ref], r_top, r_bot, ref, '10 kΩ', R10K)
        sh.wire(net, (rx[ref], r_bot), (rx[ref], j(pin_name)[1]))
    sh.wire('3V3', (rx['R5'], r_top), (rx['R5'], v3[1]), v3)
    sh.wire('GND', (rx['R3'], r_top), (rx['R3'], gt[1]), gt)
    sh.wire('GND', (rx['R4'], r_top), (rx['R4'], gt[1]))

    # 5 V outputs down to their series resistors (R6-R8) below the bus, which soften the
    # edges sent down the cable, then up onto the bus. Each resistor sits right of every
    # chip pin its bus line feeds.
    r_top = bus['U2_DIN'] + 30
    r_bot = r_top + 60
    sres = {'LOAD': ('R6', 760, r_bot + 56), 'DIN': ('R7', 690, r_bot + 70), 'CLK': ('R8', 875, r_bot + 42)}
    assert sres['DIN'][1] > u1_din and sres['LOAD'][1] > u1_load and sres['CLK'][1] > u1_clk
    for net, (ref, x, row) in sres.items():
        resistor(sh, ref, x, r_top, r_bot, ref, '330 Ω', R330)
        sh.wire(net, (x, r_top), (x, bus[net]))
        sh.wire(f'{net}_U6', (x, r_bot), (x, row))
    a = pin('U1', 1)
    sh.wire('DIN_U6', u(6), (l6['OUT_DIN'], u(6)[1]), (l6['OUT_DIN'], sres['DIN'][2]), (sres['DIN'][1], sres['DIN'][2]))
    sh.wire('DIN', (sres['DIN'][1], bus['DIN']), (u1_din, bus['DIN']), (u1_din, a[1]), a)
    sh.wire('LOAD_U6', u(3), (l6['OUT_LOAD'], u(3)[1]), (l6['OUT_LOAD'], sres['LOAD'][2]), (sres['LOAD'][1], sres['LOAD'][2]))
    sh.wire('LOAD', (sres['LOAD'][1], bus['LOAD']), (u2l['LOAD'], bus['LOAD']), (u2l['LOAD'], pin('U2', 12)[1]), pin('U2', 12))
    sh.wire('LOAD', (u1_load, bus['LOAD']), (u1_load, pin('U1', 12)[1]), pin('U1', 12))
    sh.wire('CLK_U6', u(8), (xr + 10, u(8)[1]), (xr + 10, under['CLK']), (l6['UP_CLK'], under['CLK']),
            (l6['UP_CLK'], sres['CLK'][2]), (sres['CLK'][1], sres['CLK'][2]))
    sh.wire('CLK', (sres['CLK'][1], bus['CLK']), (u2_clk, bus['CLK']), (u2_clk, pin('U2', 13)[1]), pin('U2', 13))
    sh.wire('CLK', (u1_clk, bus['CLK']), (u1_clk, pin('U1', 13)[1]), pin('U1', 13))
    # C7, the display board's bulk capacitor, hangs from the 5 V bus beside them.
    c7x = 560
    sh.wire('+5V', (c7x, bus['+5V']), (c7x, r_top))
    elcap(sh, 'C7', c7x, r_top, r_bot, 'C7', '220 µF')
    sh.wire('GND', (c7x, r_bot), (c7x - 20, r_bot), (c7x - 20, bus['GND']))
    # DOUT of U1 to DIN of U2.
    a, b = pin('U1', 24), pin('U2', 1)
    sh.wire('U2_DIN', a, (u1_dout, a[1]), (u1_dout, bus['U2_DIN']), (u2l['U2_DIN'], bus['U2_DIN']),
            (u2l['U2_DIN'], b[1]), b)

    # U6 supply, C5, and the unused channel 4 (disabled, input tied high).
    c5x = xr + 38
    sh.wire('+5V', u(14), (xr + 10, u(14)[1]), (xr + 10, u(12)[1]))
    sh.wire('+5V', u(13), (xr + 10, u(13)[1]))
    sh.wire('+5V', u(12), (c5x, u(12)[1]))
    sh.wire('GND', u(10), (c5x, u(10)[1]))
    cercap(sh, 'C5', c5x, u(12)[1], u(10)[1], 'C5', '100 nF')
    r6 = {n: xr + 108 + i * LANE for i, n in enumerate(cfg['u6r'])}
    sh.wire('GND', (c5x, u(10)[1]), (r6['GND'], u(10)[1]), (r6['GND'], under['GND']))
    sh.wire('+5V', (c5x, u(12)[1]), (r6['+5V'], u(12)[1]), (r6['+5V'], under['+5V']))
    # U6 ground pins on the left, joined by one lane that also feeds the bus.
    sh.wire('GND', u(1), (l6['GND'], u(1)[1]), (l6['GND'], under['GND']))
    sh.wire('GND', u(4), (l6['GND'], u(4)[1]))
    sh.wire('GND', u(7), (l6['GND'], u(7)[1]))
    # Power: USB 5 V from VU through D2, or 5 V on J4 through D1, around the bottom of the board.
    # J4 also feeds the NodeMCU's VIN, so the NodeMCU runs when only J4 is powered.
    xbr = NB_X0 + NB_W + STUB
    xa0, xg, xvu, xvin = xbr + 10, xbr + 44, xbr + 57, xbr + 124
    vu = j('VU')
    d2a, d2k = vu[1] + 38, vu[1] + 98
    sh.wire('USB_5V', vu, (xvu, vu[1]), (xvu, d2a))
    diode(sh, 'D2', xvu, d2a, d2k, 'D2', '1N5817')
    d1k = under['+5V'] + 26
    d1a = d1k + 60
    sh.wire('+5V', (xvu, d2k), (xvu, d1k))
    sh.wire('+5V', (xvu, under['+5V']), (l6['UP_5V'], under['+5V']), (l6['UP_5V'], bus['+5V']), (u2_v5, bus['+5V']))
    diode(sh, 'D1', xvu, d1a, d1k, 'D1', '1N5817')
    # C6, the bulk capacitor, hangs from the 5 V line below the board; its GND joins J4's.
    c6x, c6t, c6b = xvu - 123, under['+5V'] + 14, under['+5V'] + 76
    sh.wire('+5V', (c6x, under['+5V']), (c6x, c6t))
    elcap(sh, 'C6', c6x, c6t, c6b, 'C6', '470 µF')
    j4 = d1a + 30
    header2(sh, 'J4', [('2', 'G', xvu - 26), ('1', '+', xvu)], j4, 'J4 · 5 V in', '5 V only')
    sh.wire('EXT_5V', (xvu, d1a), (xvu, j4))
    sh.wire('EXT_5V', (xvu, d1a + 15), (xvin, d1a + 15), (xvin, j('VIN')[1]), j('VIN'))
    sh.wire('GND', j('G'), (xg, j('G')[1]), (xg, under['GND']), (l6['GND'], under['GND']))
    sh.wire('GND', (xvu - 26, j4), (xvu - 26, under['GND']))
    sh.wire('GND', (c6x, c6b), (xvu - 26, c6b))
    sh.wire('GND', (l6['GND'], bus['GND']), (u2l['GND'], bus['GND']))
    # Brightness pot under the board: 3.3 V from the left-hand 3V pin, wiper to A0, GND from the G lane.
    pt = nb_pin_y(14) + NB_BOT + 16
    pot(sh, 'RV1', xa0, pt, 'RV1 · brightness', '100 kΩ linear (B100K)')
    sh.wire('POT', j('A0'), (xa0, j('A0')[1]), (xa0, pt))
    sh.wire('3V3', j('3V'), (LANE_X - 8, j('3V')[1]), (LANE_X - 8, pt), P[('RV1', '3')])
    sh.wire('GND', (xg, pt), P[('RV1', '1')])
    # GPS module (optional) left of the board, facing D2 and D1. Its RX is above its TX but
    # D1 is below D2, so the two lines cross once, as they do on the circuit board.
    xt = xbl - 60
    gy = [nb_pin_y(10) + NB_P / 2 + k * NB_P for k in range(4)]
    gps(sh, 'U7', xt, [('1', 'VCC', gy[0]), ('2', 'RX', gy[1]), ('3', 'TX', gy[2]), ('4', 'GND', gy[3])],
        'U7 · GPS', 'GY-GPS6MV2')
    xgg, xtx, xrx, xvc = xt + 12, xt + 24, xt + 36, xt + 48
    sh.wire('3V3', P[('U7', '1')], (xvc, gy[0]), (xvc, j('3V')[1]))
    sh.wire('GPS_RX', P[('U7', '2')], (xrx, gy[1]), (xrx, j('D1')[1]), j('D1'))
    sh.wire('GPS_TX', P[('U7', '3')], (xtx, gy[2]), (xtx, j('D2')[1]), j('D2'))
    sh.wire('GND', P[('U7', '4')], (xgg, gy[3]), (xgg, under['GND']))

    # Power, resistors and capacitors for each chip.
    band_top = CH_Y0 + CH_H + 18          # 5 V branch for the capacitors
    band_bot = band_top + 66               # GND branch for the capacitors
    for ref, x0, v5x, isetx, gndx, rr, ce, cc in (
            ('U2', U2_X0, u2_v5, u2_iset, u2l['GND'], 'R2', 'C3', 'C4'),
            ('U1', U1_X0, u1_v5, u1_iset, u1_gnd, 'R1', 'C1', 'C2')):
        v = pin(ref, 19)
        sh.wire('+5V', v, (v5x, v[1]), (v5x, bus['+5V']))
        g4, g9 = pin(ref, 4), pin(ref, 9)
        sh.wire('GND', (gndx, bus['GND']), (gndx, g4[1]), g4)
        sh.wire('GND', (gndx, g9[1]), g9)
        # Resistor hangs from the ISET lane and returns to the 5 V lane.
        i18 = pin(ref, 18)
        r_top, r_bot = band_top + 4, band_bot - 4
        sh.wire(f'{ref}_ISET', i18, (isetx, i18[1]), (isetx, r_top))
        resistor(sh, rr, isetx, r_top, r_bot, rr, '18 kΩ')
        sh.wire('+5V', (isetx, r_bot), (isetx, r_bot + 10), (v5x, r_bot + 10))
        # Capacitors under the chip between a 5 V branch and a GND branch.
        cx1, cx2 = x0 + 38, x0 + 98
        sh.wire('+5V', (v5x, band_top), (cx2, band_top))
        sh.wire('+5V', (cx2, band_top), (cx1, band_top))
        sh.wire('GND', (gndx, band_bot), (cx1, band_bot))
        sh.wire('GND', (cx1, band_bot), (cx2, band_bot))
        elcap(sh, ce, cx1, band_top, band_bot, ce, '10 µF')
        cercap(sh, cc, cx2, band_top, band_bot, cc, '100 nF')
    # Taps from the bus to the U1 side.
    return sh, dict(u1_din=u1_din, xs5=xs5)


# ---------------------------------------------------------------- geometry checks
def segs(pts):
    return list(zip(pts, pts[1:]))


def on_seg(p, a, b, interior=False):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if x1 == x2 == x and min(y1, y2) <= y <= max(y1, y2):
        return not interior or (y != y1 and y != y2)
    if y1 == y2 == y and min(x1, x2) <= x <= max(x1, x2):
        return not interior or (x != x1 and x != x2)
    return False


def crossings(sh):
    """(vertical segment index info, crossing point) for every crossing of two different nets."""
    hs, vs = [], []
    for wi, (net, pts) in enumerate(sh.wires):
        for si, (a, b) in enumerate(segs(pts)):
            if a[1] == b[1]:
                hs.append((net, a, b))
            elif a[0] == b[0]:
                vs.append((net, a, b, wi, si))
            else:
                raise ValueError(f'diagonal segment in {net}: {a} {b}')
    out = []
    for vnet, va, vb, wi, si in vs:
        x = va[0]
        ylo, yhi = sorted((va[1], vb[1]))
        for hnet, ha, hb in hs:
            y = ha[1]
            xlo, xhi = sorted((ha[0], hb[0]))
            if xlo < x < xhi and ylo < y < yhi:
                out.append((vnet, hnet, wi, si, (x, y)))
    return out


def check(sh):
    errors = []
    # Collinear overlaps between different nets, and wire ends touching another net.
    all_segs = [(net, a, b) for net, pts in sh.wires for a, b in segs(pts)]
    for i, (n1, a1, b1) in enumerate(all_segs):
        for n2, a2, b2 in all_segs[i + 1:]:
            if n1 == n2:
                continue
            if a1[0] == b1[0] == a2[0] == b2[0]:
                lo1, hi1 = sorted((a1[1], b1[1])); lo2, hi2 = sorted((a2[1], b2[1]))
                if min(hi1, hi2) > max(lo1, lo2):
                    errors.append(f'overlap {n1} / {n2} at x={a1[0]}')
            if a1[1] == b1[1] == a2[1] == b2[1]:
                lo1, hi1 = sorted((a1[0], b1[0])); lo2, hi2 = sorted((a2[0], b2[0]))
                if min(hi1, hi2) > max(lo1, lo2):
                    errors.append(f'overlap {n1} / {n2} at y={a1[1]}')
    for net, pts in sh.wires:
        for e in (pts[0], pts[-1]):
            for n2, a, b in all_segs:
                if n2 != net and on_seg(e, a, b):
                    errors.append(f'{net} end {e} touches {n2}')
    for key, tip in sh.pins.items():
        for n2, a, b in all_segs:
            if on_seg(tip, a, b) and tip not in (a, b):
                errors.append(f'pin {key} sits inside a {n2} wire')
    # Wires must stay out of part bodies.
    for net, a, b in all_segs:
        for x0, y0, x1, y1, ref in sh.bodies:
            if a[0] == b[0]:
                lo, hi = sorted((a[1], b[1]))
                if x0 < a[0] < x1 and lo < y1 and hi > y0:
                    errors.append(f'{net} enters {ref} at x={a[0]}')
            else:
                lo, hi = sorted((a[0], b[0]))
                if y0 < a[1] < y1 and lo < x1 and hi > x0:
                    errors.append(f'{net} enters {ref} at y={a[1]}')
    return errors


def connectivity(sh):
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    for wi, (net, pts) in enumerate(sh.wires):
        find(('w', wi))
        for wj, (net2, pts2) in enumerate(sh.wires):
            if wj == wi:
                continue
            for e in (pts[0], pts[-1]):
                if any(on_seg(e, a, b) for a, b in segs(pts2)):
                    union(('w', wi), ('w', wj))
        for key, tip in sh.pins.items():
            if tip in (pts[0], pts[-1]):
                union(('w', wi), ('p',) + key)
    for key in sh.pins:                     # pins the NodeMCU joins on its own board
        if ALIAS in key[1]:
            union(('p',) + key, ('p', key[0], key[1].split(ALIAS)[0]))
    groups = defaultdict(set)
    for key in sh.pins:
        groups[find(('p',) + key)].add(key)
    return [g for g in groups.values() if len(g) > 1]


def verify(sh):
    drawn = {frozenset(f'{r}.{n.split(ALIAS)[0]}' for r, n in g) for g in connectivity(sh)}
    want = {frozenset(f'{r}.{n}' for r, n, _ in net['pins']) for net in NETS['nets'] if len(net['pins']) > 1}
    missing, extra = want - drawn, drawn - want
    for m in missing:
        print('MISSING net', sorted(m))
    for e in extra:
        print('EXTRA net', sorted(e))
    drawn_nc = {f'{r}.{n}' for r, n in sh.nc}
    want_nc = {f'{r}.{n}' for r, n, _ in NETS['nocon_pins']}
    if drawn_nc != want_nc:
        print('NC mismatch', drawn_nc ^ want_nc)
    return not missing and not extra and drawn_nc == want_nc


# ---------------------------------------------------------------- optimiser
def cost(cfg):
    sh, _ = build(cfg)
    return len(crossings(sh)) + 1000 * len(check(sh))


def optimize(cfg):
    best = cost(cfg)
    improved = True
    while improved:
        improved = False
        for key in cfg:
            n = len(cfg[key])
            for i in range(n):
                for k in range(i + 1, n):
                    trial = {kk: list(v) for kk, v in cfg.items()}
                    trial[key][i], trial[key][k] = trial[key][k], trial[key][i]
                    c = cost(trial)
                    if c < best:
                        best, cfg, improved = c, trial, True
        print('crossings', best, file=sys.stderr)
    return cfg


# ---------------------------------------------------------------- render
def render(sh, info):
    hop = 4.5
    xs = crossings(sh)
    hops = defaultdict(list)
    for vnet, hnet, wi, si, pt in xs:
        hops[(wi, si)].append(pt[1])
    # Junction dots: a wire end inside another wire of the same net, or three ends meeting.
    dots = set()
    ends = defaultdict(int)
    for net, pts in sh.wires:
        for e in (pts[0], pts[-1]):
            ends[(net, e)] += 1
            for net2, pts2 in sh.wires:
                if net2 == net and pts2 is not pts and any(on_seg(e, a, b, interior=True) for a, b in segs(pts2)):
                    dots.add((net, e))
    pin_pts = set(sh.pins.values())
    for (net, e), n in ends.items():
        if n + (e in pin_pts) >= 3:
            dots.add((net, e))
    out = []
    for wi, (net, pts) in enumerate(sh.wires):
        d = [f'M{pts[0][0]:g},{pts[0][1]:g}']
        for si, (a, b) in enumerate(segs(pts)):
            ys = sorted(hops.get((wi, si), []), reverse=b[1] < a[1])
            for y in ys:
                s = 1 if b[1] > a[1] else -1
                d.append(f'L{a[0]:g},{y - s * hop:g}')
                d.append(f'A{hop},{hop} 0 0 {1 if s > 0 else 0} {a[0]:g},{y + s * hop:g}')
            d.append(f'L{b[0]:g},{b[1]:g}')
        width = 2.6 if net in POWER + ('GND', '3V3') else 1.8
        dash = ' stroke-dasharray="7 4"' if net.endswith('3V3') or net.startswith('GPS_') else ''
        out.append(f'<path d="{" ".join(d)}" fill="none" stroke="{net_color(net)}" stroke-width="{width}"{dash} '
                   f'stroke-linejoin="round" stroke-linecap="round"><title>{esc(net)}</title></path>')
    for net, e in sorted(dots):
        out.append(f'<circle cx="{e[0]:g}" cy="{e[1]:g}" r="3.6" fill="{net_color(net)}"/>')
    return out, len(xs), len(dots)


def legend_and_text(sh):
    o = []
    o.append(text(40, 52, 'Epoch Clock · wiring diagram', 28, C['ink'], 'start', '700', 'sans'))
    o.append(text(40, 76, 'Every pin connection, including R1–R8, C1–C7, D1–D2, the brightness pot, the optional GPS module and the 74AHCT125 buffer. '
                  'Generated from tools/netlist.json and checked against it.',
                  13, C['muted'], 'start', None, 'sans'))
    for x0, title, sub in sh.titles:
        o.append(f'<text x="{x0}" y="{TITLE_Y}" class="var-sans" font-size="15" fill="{C["ink"]}">'
                 f'<tspan font-weight="700">{esc(title)}</tspan>'
                 f'<tspan fill="{C["muted"]}" font-size="12" dx="10">{esc(sub)}</tspan></text>')
    x = LEGEND_X
    y = 128
    o.append(text(x, y, 'Wire colours', 15, C['ink'], 'start', '700', 'sans'))
    rows = [('+5V', '5 V: USB via D2, J4 via D1', 2.6), ('GND', 'Ground', 2.6), ('U1_SEG_A', 'Segment lines A–G, DP', 1.8),
            ('U1_DIG0', 'Digit lines (common cathodes)', 1.8), ('DIN', 'DIN · U6 → U1, U1 DOUT → U2', 1.8),
            ('CLK', 'CLK · U6 → both chips', 1.8), ('LOAD', 'LOAD · U6 → both chips', 1.8),
            ('DIN_3V3', 'Dashed: 3.3 V, D7 D5 D6 → U6, pot, GPS', 1.8), ('POT', 'Pot wiper → A0 (brightness)', 1.8),
            ('GPS_TX', 'GPS · TX → D2, D1 → RX', 1.8), ('U1_ISET', 'ISET → resistor → 5 V', 1.8)]
    for i, (net, label, wd) in enumerate(rows):
        yy = y + 26 + i * 18
        if net == 'DIN_3V3' or net.startswith('GPS_'):
            col = C['muted'] if net == 'DIN_3V3' else net_color(net)
            o.append(f'<line x1="{x}" y1="{yy - 4}" x2="{x + 34}" y2="{yy - 4}" stroke="{col}" stroke-width="{wd + 0.6}" stroke-dasharray="7 4"/>')
        else:
            o.append(f'<line x1="{x}" y1="{yy - 4}" x2="{x + 34}" y2="{yy - 4}" stroke="{net_color(net)}" stroke-width="{wd + 0.6}" stroke-linecap="round"/>')
        o.append(text(x + 44, yy, label, 12.5, C['ink'], 'start', None, 'sans'))
    y += 26 + len(rows) * 18 + 18
    o.append(text(x, y, 'Reading the drawing', 15, C['ink'], 'start', '700', 'sans'))
    yy = y + 26
    o.append(f'<line x1="{x}" y1="{yy - 4}" x2="{x + 34}" y2="{yy - 4}" stroke="{C["seg"]}" stroke-width="1.8"/>')
    o.append(f'<line x1="{x + 17}" y1="{yy - 18}" x2="{x + 17}" y2="{yy - 4}" stroke="{C["seg"]}" stroke-width="1.8"/>')
    o.append(f'<circle cx="{x + 17}" cy="{yy - 4}" r="3.6" fill="{C["seg"]}"/>')
    o.append(text(x + 44, yy, 'Dot: wires joined', 12.5, C['ink'], 'start', None, 'sans'))
    yy += 26
    o.append(f'<line x1="{x}" y1="{yy - 4}" x2="{x + 34}" y2="{yy - 4}" stroke="{C["seg"]}" stroke-width="1.8"/>')
    o.append(f'<path d="M{x + 17},{yy - 18} L{x + 17},{yy - 8.5} A4.5,4.5 0 0 1 {x + 17},{yy + 0.5} L{x + 17},{yy + 8}" fill="none" stroke="{C["dig"]}" stroke-width="1.8"/>')
    o.append(text(x + 44, yy, 'Hop: wires cross, not joined', 12.5, C['ink'], 'start', None, 'sans'))
    yy += 26
    o.append(f'<line x1="{x}" y1="{yy - 4}" x2="{x + 20}" y2="{yy - 4}" class="pinstub"/>')
    o.append(nc_mark(x + 20, yy - 4))
    o.append(text(x + 44, yy, 'Cross: pin left unconnected', 12.5, C['ink'], 'start', None, 'sans'))
    # Segment key.
    y = yy + 34
    o.append(text(x, y, 'Segment letters', 15, C['ink'], 'start', '700', 'sans'))
    gx, gy = x + 40, y + 66
    o.extend(seven_seg(gx, gy, 44, 76, 8, '#e9b9b3'))
    for s, (dx, dy) in dict(a=(0, -46), b=(32, -19), c=(32, 19), d=(0, 47), e=(-32, 19), f=(-32, -19), g=(0, 4)).items():
        o.append(text(gx + dx, gy + dy + 4, s, 12, C['ink'], 'middle', '700'))
    o.append(text(gx + 38, gy + 40, 'DP', 11, C['ink'], 'start', '700'))
    o.append(text(x + 110, y + 34, 'U1 SEG A goes to pin a', 12, C['muted'], 'start', None, 'sans'))
    o.append(text(x + 110, y + 50, 'on both 5641AS; U2 SEG A', 12, C['muted'], 'start', None, 'sans'))
    o.append(text(x + 110, y + 66, 'goes to pin a on the 5261AS.', 12, C['muted'], 'start', None, 'sans'))
    assert gy + 60 < NB_Y0 - 48, ('legend runs into the board title', gy)
    # Build notes in a band along the bottom.
    y = NOTES_Y
    o.append(f'<line x1="40" y1="{y - 34}" x2="{W - 40}" y2="{y - 34}" stroke="{C["faint"]}" stroke-width="1"/>')
    o.append(text(40, y, 'Build notes', 15, C['ink'], 'start', '700', 'sans'))
    cols = [
        ['Displays are drawn from the front. Pin order',
         'is true; spacing is widened. U1, U2 and U6 are',
         'seen from above, notch up, pin 1 at the dot.',
         'J1 is seen from the top with USB up. Only the',
         'pins drawn with leads are used.'],
        ['U1, U2, R1, R2, C1–C4 and C7 sit on the display',
         'board. C1, C3, C6 and C7 are polarised: + to 5 V,',
         'striped side to GND. Connect both GND pins',
         '(4 and 9) on each MAX7219. R3–R5 hold D5 and',
         'D7 low and D6 high while the NodeMCU boots,',
         'so the MAX7219s see no stray clock or latch.'],
        ['U6 lifts the 3.3 V signals to 5 V: a MAX7219',
         'needs 3.5 V for a logic high. R6–R8 soften its',
         'edges for the cable. U6 channel 4 is unused:',
         '4OE and 4A go to 5 V, 4Y stays open. U2 pins',
         '3, 5–8, 10 and 24 stay unconnected. U7, the',
         'GPS module, is optional and runs on 3.3 V.'],
        ['Power: USB into the NodeMCU, or 5 V on J4',
         '(5 V only, 1 A or more). D1 and D2 let both be',
         'connected at once; C6 smooths the rail, which',
         'sits near 4.7 V. RV1 sets the brightness: turn',
         'it clockwise (toward pin 3) for brighter. Leave',
         'D3, D4 and D8 free (boot pins).'],
    ]
    colw = (W - 80) / len(cols)
    for ci, lines in enumerate(cols):
        for i, line in enumerate(lines):
            o.append(text(40 + ci * colw, y + 26 + i * 17, line, 12.5, C['ink'], 'start', None, 'sans'))
    return o


def nc_mark(x, y):
    r = 4
    return (f'<path d="M{x - r},{y - r} L{x + r},{y + r} M{x - r},{y + r} L{x + r},{y - r}" '
            f'stroke="#b4232a" stroke-width="2" stroke-linecap="round"/>')


def write(sh, info):
    wires, ncross, ndots = render(sh, info)
    head = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Epoch Clock wiring diagram</title>
<desc id="d">Pin-level wiring of the Epoch Clock: a NodeMCU ESP8266 board (J1) drives two daisy-chained MAX7219 display drivers (U1, U2) from pins D7 (DIN), D5 (CLK) and D6 (LOAD) through a 74AHCT125 buffer (U6) that lifts the 3.3 volt signals to 5 volts, and 330 ohm series resistors (R6, R7, R8) that soften their edges for the cable to the display board. U1 drives two 5641AS four-digit displays (U3, U4); U2 drives one 5261AS two-digit display (U5). R1 and R2 (18 kilohm) set the segment current. R3 and R4 (10 kilohm) pull D5 and D7 to ground and R5 (10 kilohm) pulls D6 to 3.3 volts, so the MAX7219s see no stray clock or latch edges while the NodeMCU boots; C1 and C3 (10 microfarad) and C2, C4 and C5 (100 nanofarad) decouple the chips, C6 (470 microfarad) smooths the 5 volt rail, and C7 (220 microfarad) steadies it on the display board. The 5 volt rail comes from the NodeMCU's USB (VU pin) through diode D2, or from a 5 volt supply on J4 through diode D1; J4 also feeds the NodeMCU's VIN pin. A 100 kilohm brightness potentiometer (RV1) sits across the NodeMCU's 3.3 volt and ground pins with its wiper on A0. An optional GY-GPS6MV2 GPS module (U7) runs on the same 3.3 volts, with its TX pin on D2 and its RX pin on D1.</desc>
<style>
.var-mono {{ font-family: "JetBrains Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; }}
.var-sans {{ font-family: "Source Sans 3", "Helvetica Neue", Helvetica, Arial, sans-serif; }}
.pinstub {{ stroke: {C["lead"]}; stroke-width: 2.4; stroke-linecap: butt; }}
</style>
<rect width="{W}" height="{H}" fill="{C["bg"]}"/>
'''
    body = []
    body += sh.parts
    body += wires
    for ref, num in sorted(sh.nc):
        x, y = sh.pins[(ref, num)]
        body.append(nc_mark(x, y))
    body += legend_and_text(sh)
    svg = head + '\n'.join(body) + '\n</svg>\n'
    open(OUT, 'w').write(svg)
    return ncross, ndots


cfg = {k: list(v) for k, v in DEFAULT.items()}
if OPTIMIZE:
    cfg = optimize(cfg)
    print(json.dumps(cfg, indent=1), file=sys.stderr)
sh, info = build(cfg)
errs = check(sh)
for e in errs:
    print('CHECK', e)
ok = verify(sh)
ncross, ndots = write(sh, info)
print(f'wires={len(sh.wires)} crossings={ncross} dots={ndots} check_errors={len(errs)} netlist_match={ok}')
sys.exit(0 if ok and not errs else 1)
