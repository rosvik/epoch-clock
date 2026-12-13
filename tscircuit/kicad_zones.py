"""Give a board tscircuit exported to KiCad one ground zone per copper layer, for KiCad to fill.

tscircuit exports its poured copper as zones whose outlines are the pour's pieces: the
board-sized pour, with its holes as extra outlines, and each island left inside a hole
as a zone of its own. KiCad refills zones from their outlines, so the pieces add
nothing, and a sliver of an island that crosses a hole's outline is an error
("copper zones intersect"). This keeps each layer's board-sized outline, drops the rest,
and leaves rule areas (the antenna keepout) alone. KiCad then fills the pours with its
own clearances, as the KiCad boards' ground zones are filled.

usage: kicad_zones.py board.kicad_pcb   (rewrites the file)
"""
import re
import sys


def blocks(s, head):
    """Yield (start, end) of every top-level-or-nested '(head ...)' s-expression in s."""
    for m in re.finditer(r'\(' + head + r'[\s)]', s):
        depth, i = 0, m.start()
        while True:
            c = s[i]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    yield m.start(), i + 1
                    break
            elif c == '"':
                i = s.index('"', i + 1)
            i += 1


def area(poly):
    pts = [tuple(map(float, p)) for p in re.findall(r'\(xy ([-\d.e]+) ([-\d.e]+)\)', poly)]
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2


path = sys.argv[1]
s = open(path).read()
zones = list(blocks(s, 'zone'))
kept, dropped, out, last = {}, 0, [], 0
for a, b in zones:
    z = s[a:b]
    if '(keepout' in z:
        continue
    layer = re.search(r'\(layer "?([^")\s]+)', z).group(1)
    polys = [z[pa:pb] for pa, pb in blocks(z, 'polygon')]
    biggest = max(polys, key=area)
    if layer not in kept or area(biggest) > kept[layer][1]:
        kept[layer] = ((a, b), area(biggest), biggest)

for a, b in zones:
    z = s[a:b]
    if '(keepout' in z:
        continue
    layer = re.search(r'\(layer "?([^")\s]+)', z).group(1)
    out.append(s[last:a])
    if kept[layer][0] == (a, b):
        # The zone with its largest outline only, and no fill: KiCad refills it.
        head = z[:min(pa for pa, _ in blocks(z, 'polygon'))]
        out.append(head + kept[layer][2] + ')')
    else:
        dropped += 1
    last = b
out.append(s[last:])
open(path, 'w').write(''.join(out))
print(f'{path}: one zone on each of {sorted(kept)}, {dropped} other zones dropped')
