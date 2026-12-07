"""Write a board's schematic from netlist.json.

Every pin gets a global net label, a power symbol (+5V, GND, 3V3) or a no-connect flag
right at its end; there are no wires. KiCad joins pins whose labels share a
name, so the drawing only has to place the symbols. The main schematic also
holds the parts that plug into its headers, RV1 into J5 and U7 into J6, marked
as not on the board. J2 and J3 appear on both schematics: Dupont cables join
them pin for pin.

The symbols come from KiCad's library and from pcb/epoch-clock.kicad_sym, the
footprints and values from parts.py. UUIDs are derived from names, so a rebuild
writes the same file. Run `kicad-cli sch upgrade --force` on the result to put
it in KiCad's own format.

usage: schematic.py netlist.json main|display OUT.kicad_sch
"""
import copy
import json
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from connectors import J2_PINS, J3_PINS, NODEMCU_PADS  # noqa: E402
from parts import DISPLAY, MAIN, OFF_BOARD, SYMBOLS  # noqa: E402
from sexpr import Sym, dump, find, find_all  # noqa: E402
from symlib import Library  # noqa: E402

POWER = {'+5V': 'power:+5V', 'GND': 'power:GND', '3V3': 'power:+3V3'}   # net -> power symbol
DISPLAY_REFS = ('U3', 'U4', 'U5')


# Layouts: (ref, unit, x, y[, rotation]) in mm on the page, y down.
MAIN_LAYOUT = [
    ('J1', 1, 40.64, 55.88),
    ('R3', 1, 22.86, 99.06), ('R4', 1, 35.56, 99.06), ('R5', 1, 48.26, 99.06),
    ('U6', 1, 88.9, 30.48), ('U6', 2, 88.9, 50.8), ('U6', 3, 88.9, 71.12), ('U6', 4, 88.9, 91.44),
    ('U6', 5, 119.38, 50.8), ('C5', 1, 129.54, 50.8),
    ('J4', 1, 157.48, 30.48), ('D1', 1, 157.48, 48.26), ('D2', 1, 157.48, 60.96),
    ('C6', 1, 157.48, 76.2),
    ('J5', 1, 220.98, 30.48), ('RV1', 1, 243.84, 30.48, 180),
    ('J6', 1, 220.98, 60.96), ('U7', 1, 254.0, 60.96),
    ('R1', 1, 43.18, 119.38), ('C1', 1, 17.78, 142.24), ('C2', 1, 30.48, 142.24), ('U1', 1, 63.5, 134.62),
    ('J2', 1, 111.76, 134.62),
    ('R2', 1, 152.4, 119.38), ('C3', 1, 129.54, 142.24), ('C4', 1, 142.24, 142.24), ('U2', 1, 175.26, 134.62),
    ('J3', 1, 226.06, 134.62),
    ('H1', 1, 236.22, 91.44), ('H2', 1, 246.38, 91.44), ('H3', 1, 256.54, 91.44), ('H4', 1, 266.7, 91.44),
]
MAIN_FLAGS = [('+5V', 175.26, 54.61), ('GND', 185.42, 54.61)]
MAIN_NOTES = [
    (71.12, 17.78, 'U6 lifts the 3.3 V signals to 5 V. Channel 4 is unused.'),
    (17.78, 81.28, 'R3–R5 hold U6\'s inputs while the NodeMCU boots.'),
    (142.24, 20.32, 'Second 5 V input. D1 and D2 join it to the USB supply.'),
    (142.24, 88.9, 'C6 smooths the MAX7219s\' current pulses on the 5 V rail.'),
    (208.28, 20.32, 'RV1 mounts off the board and plugs into J5.'),
    (208.28, 50.8, 'The optional GPS module U7 plugs into J6.'),
    (231.14, 83.82, 'Mounting holes'),
    (88.9, 109.22, 'J2 and J3: Dupont cables to the display board\'s J2 and J3, pin for pin.'),
]
DISPLAY_LAYOUT = [
    ('U3', 1, 76.2, 50.8), ('U4', 1, 76.2, 96.52), ('U5', 1, 76.2, 144.78),
    ('J2', 1, 175.26, 63.5), ('J3', 1, 238.76, 63.5),
    ('H1', 1, 185.42, 132.08), ('H2', 1, 198.12, 132.08), ('H3', 1, 210.82, 132.08), ('H4', 1, 223.52, 132.08),
]
DISPLAY_NOTES = [
    (157.48, 33.02, 'J2 and J3: Dupont cables from the main board\'s J2 and J3, pin for pin.'),
    (177.8, 121.92, 'Mounting holes'),
    (45.72, 27.94, 'Places 10^{7}–10^{4} (U3), 10^{3}–10^{0} (U4) and 10^{9}–10^{8} (U5)'),
]


def field_spots(lib_id, unit):
    """Reference and Value positions as (dx, dy, justify) from the symbol, where the library's don't suit."""
    if lib_id in ('Device:R', 'Device:C', 'Device:C_Polarized', 'Device:R_Potentiometer'):
        d = 2.54 if lib_id != 'Device:C' and lib_id != 'Device:C_Polarized' else 3.81
        return {'Reference': (d, -1.27, 'left'), 'Value': (d, 1.27, 'left')}
    if lib_id == '74xx:74AHCT125' and unit < 5:          # above the gate, not across it
        return {'Reference': (0, -7.62, None), 'Value': (0, -5.59, None)}
    return {}


BOARDS = {
    'main': dict(parts=MAIN, layout=MAIN_LAYOUT, flags=MAIN_FLAGS, notes=MAIN_NOTES, paper='A4',
                 title='Epoch Clock main board', project='epoch-clock-main'),
    'display': dict(parts=DISPLAY, layout=DISPLAY_LAYOUT, flags=[], notes=DISPLAY_NOTES, paper='A4',
                    title='Epoch Clock display board', project='epoch-clock-display'),
}


# ---------------------------------------------------------------- nets
def pin_nets(doc, board):
    """{(ref, pin number): net} for every pin on this board's schematic, and the no-connect pins."""
    cable = {n: ('J2', str(p)) for p, n in J2_PINS.items()}
    cable.update({n: ('J3', str(p)) for p, n in J3_PINS.items()})
    nets = {}
    for net in doc['nets']:
        name = net['name']
        if name is None:
            continue
        for ref, num, _ in net['pins']:
            if (ref in DISPLAY_REFS) != (board == 'display'):
                continue
            keys = [('J1', p) for p in NODEMCU_PADS[num]] if ref == 'J1' else [(ref, num)]
            if ref in OFF_BOARD:
                keys.append((OFF_BOARD[ref], num))
            for k in keys:
                assert nets.get(k, name) == name, (k, nets[k], name)
                nets[k] = name
        if name in cable:                   # J2 and J3 are on both boards
            nets[cable[name]] = name
    nocon = {(r, n) for r, n, _ in doc['nocon_pins']}
    return nets, nocon


# ---------------------------------------------------------------- sheet
def font(size=1.27):
    return [Sym('font'), [Sym('size'), size, size]]


def effects(justify=None, hide=False, size=1.27):
    e = [Sym('effects'), font(size)]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return e


def rotate(x, y, deg):
    a = math.radians(deg)
    c, s = round(math.cos(a)), round(math.sin(a))
    return x * c - y * s, x * s + y * c


# Screen direction (dx, dy), y down, pointing away from the symbol at a pin's end.
OUT_DIR = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
LABEL = {(1, 0): (0, 'left'), (-1, 0): (180, 'right'), (0, -1): (90, 'left'), (0, 1): (270, 'right')}
# Power symbol rotation that points it away from the pin: GND hangs down, +5V and 3V3 point up.
GND_ROT = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}
UP_ROT = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}


class Sheet:
    def __init__(self, board, lib):
        self.board, self.lib = board, lib
        self.root = self.uid('root')
        self.items, self.used = [], {}
        self.points = {}               # (x, y) -> net or None (no-connect), to catch two pins meeting
        self.npwr = 0

    def uid(self, key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f'epoch-clock/{self.board}/{key}'))

    def use(self, lib_id):
        if lib_id not in self.used:
            self.used[lib_id] = self.lib.embedded(lib_id)

    def symbol(self, lib_id, ref, value, footprint, x, y, unit=1, rot=0, on_board=True, spots=None):
        """Place one unit of a symbol and return its pins as {number: (x, y, outward direction)}."""
        self.use(lib_id)
        node = self.used[lib_id]
        flag = lambda k, d: find(node, k)[1] if find(node, k) else Sym(d)
        s = [Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), x, y, rot], [Sym('unit'), unit],
             [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), flag('in_bom', 'yes')],
             [Sym('on_board'), Sym('yes') if on_board and flag('on_board', 'yes') == 'yes' else Sym('no')],
             [Sym('dnp'), Sym('no')], [Sym('uuid'), self.uid(f'sym/{ref}/{unit}')]]
        # The boards' footprints carry no datasheet or description, and the parity check compares them.
        values = {'Reference': ref, 'Value': value, 'Footprint': footprint, 'Datasheet': '', 'Description': ''}
        spots = field_spots(lib_id, unit) if spots is None else spots
        for p in find_all(node, 'property'):
            if p[1].startswith('ki_'):
                continue
            at = find(p, 'at')
            dx, dy = rotate(float(at[1]), float(at[2]), rot)
            # A field's angle turns with its symbol, so 90 on a sideways symbol reads horizontally.
            pos = [Sym('at'), x + dx, y - dy, 90 if rot in (90, 270) else float(at[3])]
            rest = [copy.deepcopy(c) for c in p[3:] if isinstance(c, list) and c[0] != 'at']   # effects, hide
            spot = spots.get(p[1])
            if spot:
                fa = 90 if rot in (90, 270) else 0
                just = spot[2]
                if just and (rot + fa) % 360 == 180:     # KiCad mirrors the justification of upside-down text
                    just = {'left': 'right', 'right': 'left'}[just]
                pos = [Sym('at'), x + spot[0], y + spot[1], fa]
                rest = [effects(just)] + [c for c in rest if c[0] == 'hide']
            s.append([Sym('property'), p[1], values.get(p[1], p[2]), pos] + rest)
        pins = {}
        for num, px, py, ang in self.lib.pins(lib_id, unit):
            dx, dy = rotate(px, py, rot)
            d = OUT_DIR[(ang + rot) % 360]
            pins[num] = (round(x + dx, 4), round(y - dy, 4), d)
        # Every unit lists every pin of the symbol, as KiCad writes it; otherwise KiCad adds the
        # missing ones with random UUIDs.
        nums = {n for n, *_ in self.lib.pins(lib_id, None)}
        for num in sorted(nums, key=lambda n: (len(n), n)):
            s.append([Sym('pin'), num, [Sym('uuid'), self.uid(f'pin/{ref}/{unit}/{num}')]])
        s.append([Sym('instances'), [Sym('project'), BOARDS[self.board]['project'],
                                     [Sym('path'), '/' + self.root, [Sym('reference'), ref], [Sym('unit'), unit]]]])
        self.items.append(s)
        return pins

    def power(self, net, x, y, d, flag=False):
        """A power symbol (or a PWR_FLAG) at (x, y), pointing in screen direction d."""
        lib_id = 'power:PWR_FLAG' if flag else POWER[net]
        rot = (UP_ROT if flag or net != 'GND' else GND_ROT)[d]
        self.npwr += 1
        ref = f'#FLG{self.npwr:02d}' if flag else f'#PWR{self.npwr:02d}'
        value = 'PWR_FLAG' if flag else net
        spots = {}
        if d[0]:                        # sideways: the value text sits beyond the symbol, reading normally
            gap = 4.8 if flag else 3.4 if net == 'GND' else 3.0
            spots = {'Value': (d[0] * gap, 0, 'left' if d[0] > 0 else 'right')}
        self.symbol(lib_id, ref, value, '', x, y, rot=rot, spots=spots)

    def label(self, net, x, y, d):
        # Global, because a local label's net is named /NAME and the boards' nets are plain NAME.
        ang, just = LABEL[d]
        self.items.append([Sym('global_label'), net, [Sym('shape'), Sym('passive')], [Sym('at'), x, y, ang],
                           effects(just), [Sym('uuid'), self.uid(f'label/{x}/{y}')],
                           [Sym('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [Sym('at'), x, y, 0], effects(just, hide=True)]])

    def no_connect(self, x, y):
        self.items.append([Sym('no_connect'), [Sym('at'), x, y], [Sym('uuid'), self.uid(f'nc/{x}/{y}')]])

    def note(self, x, y, s):
        self.items.append([Sym('text'), s, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), x, y, 0],
                           effects('left bottom'), [Sym('uuid'), self.uid(f'text/{s}')]])

    def attach(self, ref, pins, nets, nocon):
        """Give every pin its label, power symbol or no-connect flag."""
        for num, (x, y, d) in pins.items():
            net = nets.get((ref, num))
            if net is None and not (ref == 'J1' or (ref, num) in nocon or (OFF_BOARD.get(ref), num) in nocon):
                sys.exit(f'{ref}.{num} has no net and is not marked unconnected')
            if (x, y) in self.points:  # a hidden pin stacked on a visible one, as MAX7219 pin 9 on pin 4
                if self.points[(x, y)] != net:
                    sys.exit(f'{ref}.{num} meets a pin of another net at ({x}, {y})')
                continue
            self.points[(x, y)] = net
            if net is None:
                self.no_connect(x, y)
            elif net in POWER:
                self.power(net, x, y, d)
            else:
                self.label(net, x, y, d)

    def write(self, path, paper, title):
        doc = [Sym('kicad_sch'), [Sym('version'), Sym('20260306')], [Sym('generator'), 'eeschema'],
               [Sym('generator_version'), '10.0'], [Sym('uuid'), self.root], [Sym('paper'), paper],
               [Sym('title_block'), [Sym('title'), title], [Sym('rev'), '1'],
                [Sym('comment'), 1, 'Generated from tools/netlist.json by tools/schematic.py. Edit the netlist, not this file.']],
               [Sym('lib_symbols')] + [self.used[k] for k in sorted(self.used)]]
        doc += self.items
        doc.append([Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]])
        doc.append([Sym('embedded_fonts'), Sym('no')])
        open(path, 'w').write(dump(doc) + '\n')


def main():
    doc = json.load(open(sys.argv[1]))
    board, out = sys.argv[2], sys.argv[3]
    cfg = BOARDS[board]
    nets, nocon = pin_nets(doc, board)
    sheet = Sheet(board, Library())
    placed = set()
    for ref, unit, x, y, *rot in cfg['layout']:
        if ref in OFF_BOARD:
            value, footprint, on_board = doc['parts'][ref], '', False
        else:
            lib, fp, value = cfg['parts'][ref]
            footprint, on_board = f'{lib}:{fp}', True
        pins = sheet.symbol(SYMBOLS[ref], ref, value, footprint, x, y, unit=unit, rot=rot[0] if rot else 0, on_board=on_board)
        sheet.attach(ref, pins, nets, nocon)
        placed.update((ref, n) for n in pins)
    missing = set(nets) - placed
    if missing:
        sys.exit(f'pins with a net but no symbol: {sorted(missing)}')
    if set(r for r, *_ in cfg['layout']) - set(OFF_BOARD) != set(cfg['parts']):
        sys.exit('the layout and parts.py disagree')
    for net, x, y in cfg['flags']:
        sheet.power(net, x, y, (0, 1) if net == 'GND' else (0, -1))
        sheet.power(net, x, y, (0, -1) if net == 'GND' else (0, 1), flag=True)
    for x, y, s in cfg['notes']:
        sheet.note(x, y, s)
    sheet.write(out, cfg['paper'], cfg['title'])

    libs = sorted({k.split(':')[0] for k in sheet.used} - {'epoch-clock'})
    rows = ['  (lib (name "epoch-clock")(type "KiCad")(uri "${KIPRJMOD}/../epoch-clock.kicad_sym")(options "")(descr "Epoch Clock"))']
    rows += [f'  (lib (name "{l}")(type "KiCad")(uri "${{KICAD10_SYMBOL_DIR}}/{l}.kicad_sym")(options "")(descr ""))' for l in libs]
    open(os.path.join(os.path.dirname(os.path.abspath(out)), 'sym-lib-table'), 'w').write(
        '(sym_lib_table\n  (version 7)\n' + '\n'.join(rows) + '\n)\n')
    print(f'{board}: {len(placed)} pins, {len(set(nets.values()))} nets')


main()
