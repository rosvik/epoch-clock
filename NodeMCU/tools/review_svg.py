"""Review drawing of a routed board without copper fills: top tracks red, bottom tracks
blue, pads grey, vias black, courtyards dotted, silkscreen text in green.

usage (KiCad's Python): review_svg.py BOARD.kicad_pcb OUT.svg [scale]
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
out = sys.argv[2]
S = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
T = pcbnew.ToMM
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = T(bb.GetX()), T(bb.GetY())
Wd, Hd = T(bb.GetWidth()), T(bb.GetHeight())
p = lambda v: ((T(v.x) - X0) * S, (T(v.y) - Y0) * S)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd * S:.0f}" height="{Hd * S:.0f}" '
     f'viewBox="{-S} {-S} {(Wd + 2) * S:.0f} {(Hd + 2) * S:.0f}" font-family="Helvetica">',
     f'<rect x="{-S}" y="{-S}" width="{(Wd + 2) * S}" height="{(Hd + 2) * S}" fill="#f4f1e8"/>',
     f'<rect x="0" y="0" width="{Wd * S}" height="{Hd * S}" rx="{S}" fill="#dfe9d8" stroke="#333" stroke-width="{0.1 * S}"/>']
for z in b.Zones():
    if z.GetIsRuleArea():
        r = z.GetBoundingBox()
        x, y = p(r.GetOrigin())
        o.append(f'<rect x="{x}" y="{y}" width="{T(r.GetWidth()) * S}" height="{T(r.GetHeight()) * S}" fill="none" '
                 f'stroke="#c80" stroke-dasharray="{S},{S / 2}" stroke-width="{0.15 * S}"/>')
for fp in b.GetFootprints():
    c = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox()
    x, y = p(c.GetOrigin())
    o.append(f'<rect x="{x}" y="{y}" width="{T(c.GetWidth()) * S}" height="{T(c.GetHeight()) * S}" fill="none" '
             f'stroke="#888" stroke-dasharray="{0.3 * S},{0.3 * S}" stroke-width="{0.08 * S}"/>')
tracks = list(b.GetTracks())
for layer, col in ((pcbnew.B_Cu, '#2f62d6'), (pcbnew.F_Cu, '#d8342c')):
    for t in tracks:
        if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == layer:
            (x1, y1), (x2, y2) = p(t.GetStart()), p(t.GetEnd())
            o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-opacity="0.85" '
                     f'stroke-width="{T(t.GetWidth()) * S:.1f}" stroke-linecap="round"/>')
for fp in b.GetFootprints():
    for pad in fp.Pads():
        x, y = p(pad.GetPosition())
        sz = pad.GetSize(pcbnew.F_Cu)
        w, h = T(sz.x) * S, T(sz.y) * S
        ang = -pad.GetOrientation().AsDegrees()
        fill = '#9a9a9a' if pad.GetNetname() else '#d0d0d0'
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            fill = '#fff'
        rx = min(w, h) / 2 if pad.GetShape(pcbnew.F_Cu) in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL) else 0.15 * S
        o.append(f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" fill="{fill}" '
                 f'stroke="#555" stroke-width="{0.05 * S}" transform="rotate({ang} {x:.1f} {y:.1f})"/>')
        d = T(pad.GetDrillSize().x) * S / 2
        if d:
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{d:.1f}" fill="#f4f1e8"/>')
        if pad.GetNetname() and pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            o.append(f'<text x="{x:.1f}" y="{y + 0.25 * S:.1f}" font-size="{0.55 * S:.1f}" text-anchor="middle" fill="#000">{pad.GetNumber()}</text>')
    r = fp.Reference()
    x, y = p(fp.GetPosition())
    o.append(f'<text x="{x:.1f}" y="{y - 0.9 * S:.1f}" font-size="{1.2 * S:.1f}" fill="#176b2c" font-weight="bold">{fp.GetReference()}</text>')
for t in tracks:
    if t.GetClass() == 'PCB_VIA':
        x, y = p(t.GetPosition())
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{0.3 * S:.1f}" fill="#111"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{0.15 * S:.1f}" fill="#fff"/>')
o.append('</svg>')
open(out, 'w').write('\n'.join(o))
