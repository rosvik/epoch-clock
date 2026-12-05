"""Write the symbols KiCad's library lacks into pcb/epoch-clock.kicad_sym.

NodeMCU_LoLin_V3: the NodeMCU drawn with USB at the top. The pin numbers are the
NodeMCU_LoLin_V3 footprint's pad numbers: 1-15 down the left side, 16-30 down the
right, in the board's own order. The three 3V pins and the five G pins are joined
on the NodeMCU itself.

Display_5261AS: the 5261AS two-digit display, pins numbered as in the
Display_5261AS footprint and the XLITX datasheet.

GY-GPS6MV2: the GPS module, pins 1-4 in the order of its own header.

usage: symbols.py OUT.kicad_sym
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from connectors import NODEMCU_LEFT, NODEMCU_RIGHT  # noqa: E402
from sexpr import Sym, dump  # noqa: E402

OUT = sys.argv[1]
P = 2.54


def effects(hide=False, justify=None):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return e


def prop(name, value, x, y, hide=False, justify=None):
    return [Sym('property'), name, value, [Sym('at'), x, y, 0], effects(hide, justify)]


def rect(x0, y0, x1, y1, fill='background', width=0.254):
    return [Sym('rectangle'), [Sym('start'), x0, y0], [Sym('end'), x1, y1],
            [Sym('stroke'), [Sym('width'), width], [Sym('type'), Sym('default')]], [Sym('fill'), [Sym('type'), Sym(fill)]]]


def poly(*pts, width=0.508):
    return [Sym('polyline'), [Sym('pts')] + [[Sym('xy'), x, y] for x, y in pts],
            [Sym('stroke'), [Sym('width'), width], [Sym('type'), Sym('default')]], [Sym('fill'), [Sym('type'), Sym('none')]]]


def text(s, x, y):
    return [Sym('text'), s, [Sym('at'), x, y, 0], effects()]


def pin(kind, num, name, x, y, angle):
    return [Sym('pin'), Sym(kind), Sym('line'), [Sym('at'), x, y, angle], [Sym('length'), P],
            [Sym('name'), name, effects()], [Sym('number'), str(num), effects()]]


def symbol(name, footprint, descr, body, pins, on_board=True, keywords=''):
    s = [Sym('symbol'), name, [Sym('pin_names'), [Sym('offset'), 1.016]],
         [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes' if on_board else 'no')]]
    s += body[0]                           # Reference and Value fields, placed per symbol
    s += [prop('Footprint', footprint, 0, 0, hide=True), prop('Datasheet', '', 0, 0, hide=True),
          prop('Description', descr, 0, 0, hide=True)]
    if keywords:
        s.append(prop('ki_keywords', keywords, 0, 0, hide=True))
    s.append([Sym('symbol'), f'{name}_0_1'] + body[1])
    s.append([Sym('symbol'), f'{name}_1_1'] + pins)
    s.append([Sym('embedded_fonts'), Sym('no')])
    return s


syms = []

# ---------------------------------------------------------------- NodeMCU
TYPES = {'3V': 'power_out', 'VU': 'power_out', 'VIN': 'passive', 'G': 'passive', 'A0': 'input', 'RST': 'input',
         'EN': 'input'}
H = 8 * P                                  # half height: 15 pins from +7P to -7P, one pitch of margin
pins = []
for i, (lo, hi) in enumerate(zip(NODEMCU_LEFT, NODEMCU_RIGHT)):
    y = (7 - i) * P
    pins.append(pin(TYPES.get(lo, 'bidirectional'), i + 1, lo, -5 * P, y, 0))
    pins.append(pin(TYPES.get(hi, 'bidirectional'), i + 16, hi, 5 * P, y, 180))
fields = [prop('Reference', 'J', -4 * P, H + 1.27, justify='left'), prop('Value', 'NodeMCU_LoLin_V3', -4 * P, -H - 1.27, justify='left')]
body = [rect(-4 * P, H, 4 * P, -H), rect(-1.5 * P, H, 1.5 * P, H - 1.5 * P, fill='none'), text('USB', 0, H - 2.2 * P)]
syms.append(symbol('NodeMCU_LoLin_V3', 'epoch-clock:NodeMCU_LoLin_V3',
                   'NodeMCU ESP8266 board (ESP-12E, CH340), LoLin V3 layout, USB at the top', (fields, body), pins,
                   keywords='NodeMCU ESP8266 ESP-12E LoLin'))

# ---------------------------------------------------------------- 5261AS
SEGS = [('a', 10), ('b', 9), ('c', 1), ('d', 4), ('e', 3), ('f', 6), ('g', 5), ('DP', 2)]
pins = [pin('input', n, s, -6 * P, (3 - i) * P, 0) for i, (s, n) in enumerate(SEGS)]
pins += [pin('input', 8, 'CC1', 6 * P, 3 * P, 180), pin('input', 7, 'CC2', 6 * P, 2 * P, 180)]


def digit(x, y, w=2.54, h=2.54):
    """A seven-segment 8 with its decimal point; (x, y) is the lower left corner."""
    return [poly((x, y + 2 * h), (x + w, y + 2 * h), (x + w, y), (x, y), (x, y + 2 * h)),
            poly((x, y + h), (x + w, y + h)), poly((x + w + 0.8, y), (x + w + 0.9, y))]


fields = [prop('Reference', 'U', -5 * P, 4.5 * P, justify='left'), prop('Value', 'Display_5261AS', -5 * P, -5.5 * P, justify='left')]
body = [rect(-5 * P, 4 * P, 5 * P, -5 * P)] + digit(-0.8 * P, -2.5 * P) + digit(1.2 * P, -2.5 * P)
syms.append(symbol('Display_5261AS', 'epoch-clock:Display_5261AS',
                   'XLITX 5261AS 0.56 inch two-digit seven-segment display, common cathode, 10 pins',
                   (fields, body), pins, keywords='display LED 7-segment 2-digit'))

# ---------------------------------------------------------------- GPS module
GPS = [('VCC', 'power_in'), ('RX', 'input'), ('TX', 'output'), ('GND', 'power_in')]
pins = [pin(t, i + 1, n, -4 * P, (1 - i) * P, 0) for i, (n, t) in enumerate(GPS)]
fields = [prop('Reference', 'U', -3 * P, 2.5 * P, justify='left'), prop('Value', 'GY-GPS6MV2', -3 * P, -3.5 * P, justify='left')]
body = [rect(-3 * P, 2 * P, 3 * P, -3 * P), text('GPS', 1.2 * P, -0.5 * P)]
syms.append(symbol('GY-GPS6MV2', '',
                   'GY-GPS6MV2 GPS module (u-blox NEO-6M) with patch antenna, 4-pin header, 3.3-5 V',
                   (fields, body), pins, keywords='GPS GNSS NEO-6M'))

lib = [Sym('kicad_symbol_lib'), [Sym('version'), Sym('20251024')], [Sym('generator'), 'epoch-clock'],
       [Sym('generator_version'), '10.0']] + syms
open(OUT, 'w').write(dump(lib) + '\n')
print('wrote', OUT)
