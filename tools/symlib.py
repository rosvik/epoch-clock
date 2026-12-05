"""Read symbols from KiCad's libraries and from pcb/epoch-clock.kicad_sym.

Plain Python, so both the schematic script and the board scripts (KiCad's Python) use it.
"""
import copy
import os

from sexpr import Sym, find, find_all, parse

KICAD_SYM = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
LOCAL_SYM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pcb', 'epoch-clock.kicad_sym'))


class Library:
    def __init__(self):
        self.files = {}

    def raw(self, lib, name):
        if lib not in self.files:
            path = LOCAL_SYM if lib == 'epoch-clock' else os.path.join(KICAD_SYM, lib + '.kicad_sym')
            self.files[lib] = {s[1]: s for s in find_all(parse(open(path).read()), 'symbol')}
        return self.files[lib][name]

    def flat(self, lib, name):
        """The symbol with any `extends` resolved, as KiCad embeds it in a schematic."""
        node = copy.deepcopy(self.raw(lib, name))
        ext = find(node, 'extends')
        if not ext:
            return node
        parent = self.flat(lib, ext[1])
        out = [Sym('symbol'), name]
        out += [x for x in parent[2:] if isinstance(x, list) and x[0] not in ('property', 'symbol', 'embedded_fonts')]
        props = {p[1]: p for p in find_all(parent, 'property')}     # the parent's fields, the child's win
        props.update({p[1]: p for p in find_all(node, 'property')})
        out += props.values()
        for unit in find_all(parent, 'symbol'):
            unit[1] = name + unit[1][len(parent[1]):]
            out.append(unit)
        out += [x for x in node if isinstance(x, list) and x[0] == 'embedded_fonts']
        return out

    def embedded(self, lib_id):
        lib, name = lib_id.split(':')
        node = self.flat(lib, name)
        node[1] = lib_id
        return node

    def pins(self, lib_id, unit):
        """(number, x, y, angle) for each pin of a unit (None: of all units), in the symbol's own coordinates (y up)."""
        lib, name = lib_id.split(':')
        node = self.flat(lib, name)
        out = []
        for sub in find_all(node, 'symbol'):
            u, style = (int(v) for v in sub[1].rsplit('_', 2)[1:])
            if (unit is not None and u not in (0, unit)) or style not in (0, 1):
                continue
            for p in find_all(sub, 'pin'):
                at = find(p, 'at')
                out.append((find(p, 'number')[1], float(at[1]), float(at[2]), int(float(at[3]))))
        return out

    def pin_name(self, lib_id, num):
        lib, name = lib_id.split(':')
        for sub in find_all(self.flat(lib, name), 'symbol'):
            for p in find_all(sub, 'pin'):
                if find(p, 'number')[1] == num:
                    return find(p, 'name')[1]
        raise KeyError((lib_id, num))
