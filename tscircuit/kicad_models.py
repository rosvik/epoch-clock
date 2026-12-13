"""Link a board tscircuit exported to KiCad to KiCad's own 3D models, for renders.

tscircuit links KiCad library footprints to models in its online cache; this points them
at the copies installed with KiCad, under ${KICAD10_3DMODEL_DIR}, as the KiCad boards
link them (the DIP sockets use KiCad's Socket model, as those boards do). It also gives
the 5641AS KiCad's CC56-12 model and the diodes, which use tscircuit's axial footprint
(centred, anode at -5.08 mm), KiCad's DO-41 model turned round. The NodeMCU and the
5261AS have no KiCad model, as on the KiCad boards.

usage: kicad_models.py in.kicad_pcb out.kicad_pcb
"""
import re
import sys

CACHE = 'https://kicad-mod-cache.tscircuit.com/'
DIR = '${KICAD10_3DMODEL_DIR}/'
ADD = {  # footprint name -> (model, x offset in mm, z rotation)
    'tscircuit:5641AS': ('Display_7Segment.3dshapes/CC56-12GWA.step', 0, 0),
    'tscircuit:1N5817': ('Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step', 5.08, 180),
}


def local(m):
    lib, name = m.group(1), m.group(2).replace('_Socket_LongPads', '_Socket')
    return f'(model "{DIR}{lib}.3dshapes/{name}.step"'


s = open(sys.argv[1]).read()
s = re.sub(r'\(model "' + re.escape(CACHE) + r'([^/"]+)/([^"]+)\.step"', local, s)

out, last = [], 0
for m in re.finditer(r'\(footprint\s+"([^"]+)"', s):
    if m.group(1) not in ADD:
        continue
    depth, i = 0, m.start()
    while True:                       # find the footprint's closing parenthesis
        c = s[i]
        if c == '"':
            i = s.index('"', i + 1)
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                break
        i += 1
    path, dx, rz = ADD[m.group(1)]
    out.append(s[last:i])
    out.append(f'\n    (model "{DIR}{path}" (offset (xyz {dx} 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 {rz})))\n  ')
    last = i
out.append(s[last:])
open(sys.argv[2], 'w').write(''.join(out))
