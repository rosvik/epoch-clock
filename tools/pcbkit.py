"""Shared code for the Epoch Clock boards: placement through KiCad's pcbnew API and
a small two-layer grid router. Run with KiCad's bundled Python (3.9).

The router works on a 0.635 mm grid (a quarter of 2.54 mm), so footprints placed
on that grid have their pads on grid nodes and one 0.3 mm track fits between two
DIP pads. Before a track may use a node, every copper object of another net must
be at least the clearance away from the track's edge; that is precomputed per
object as "claims" on the nodes around it. Moves are horizontal or vertical only,
so the claim radius gets a 0.1 mm margin for points between nodes. KiCad's DRC
checks the result independently.
"""
import heapq
import math
import os
from array import array

import pcbnew
from sexpr import find, find_all, parse

KICAD_FP = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
LOCAL_LIB = 'epoch-clock'
LOCAL_FP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pcb', 'epoch-clock.pretty'))

G = 0.635                    # routing grid
CLEARANCE = 0.2              # copper to copper
HOLE_CLEARANCE = 0.25        # copper to a non-plated hole
EDGE_CLEARANCE = 0.5         # copper to the board edge
MARGIN = 0.1                 # for points between grid nodes
VIA_D, VIA_DRILL = 0.6, 0.3
VIA_COST, TURN_COST, AGAINST_COST = 8.0, 0.4, 0.5

BLOCK = -2                   # claim value: nobody may use this node
FREE = -1


def mm(v):
    return pcbnew.FromMM(v)


def tomm(v):
    return pcbnew.ToMM(v)


class PCB:
    """A board whose top-left corner sits at (ox, oy) on the KiCad page; all x, y below are board-local mm."""

    def __init__(self, path, w, h, ox=100.0, oy=100.0, corner=1.0):
        self.path = os.path.abspath(path)
        self.board = pcbnew.NewBoard(self.path)
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.nets, self.fps = {}, {}
        ds = self.board.GetDesignSettings()
        ds.SetCopperLayerCount(2)
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(mm(CLEARANCE))
        nc.SetTrackWidth(mm(0.3))
        nc.SetViaDiameter(mm(VIA_D))
        nc.SetViaDrill(mm(VIA_DRILL))
        self._outline(corner)

    def v(self, x, y):
        return pcbnew.VECTOR2I(mm(self.ox + x), mm(self.oy + y))

    def _shape(self, kind, layer, width):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(kind)
        s.SetLayer(layer)
        s.SetWidth(mm(width))
        self.board.Add(s)
        return s

    def _outline(self, r):
        w, h = self.w, self.h
        for a, b in (((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))):
            s = self._shape(pcbnew.SHAPE_T_SEGMENT, pcbnew.Edge_Cuts, 0.05)
            s.SetStart(self.v(*a))
            s.SetEnd(self.v(*b))
        k = r * (1 - math.sqrt(0.5))
        for (sx, sy), (mx, my), (ex, ey) in (((0, r), (k, k), (r, 0)), ((w - r, 0), (w - k, k), (w, r)),
                                             ((w, h - r), (w - k, h - k), (w - r, h)), ((r, h), (k, h - k), (0, h - r))):
            s = self._shape(pcbnew.SHAPE_T_ARC, pcbnew.Edge_Cuts, 0.05)
            s.SetArcGeometry(self.v(sx, sy), self.v(mx, my), self.v(ex, ey))

    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def place(self, ref, lib, name, value, x, y, rot=0, back=False):
        libdir = LOCAL_FP if lib == LOCAL_LIB else os.path.join(KICAD_FP, lib + '.pretty')
        fp = pcbnew.FootprintLoad(libdir, name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        self.board.Add(fp)
        fp.SetPosition(self.v(x, y))
        if rot:
            fp.SetOrientationDegrees(rot)
        if back:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        self.fps[ref] = fp
        if lib == 'MountingHole':
            fp.Reference().SetVisible(False)
        return fp

    def pad(self, ref, num):
        for p in self.fps[ref].Pads():
            if p.GetNumber() == str(num):
                return p
        raise KeyError((ref, num))

    def connect(self, net, *pins):
        n = self.net(net)
        for ref, num in pins:
            self.pad(ref, num).SetNet(n)

    def link_schematic(self, net_path):
        """Link every footprint to its schematic symbol the way KiCad's Update PCB from
        Schematic does: symbol path, sheet name and sheet file, read from the netlist KiCad
        exports from the schematic (`kicad-cli sch export netlist --format kicadsexpr`).
        Without the link, Update PCB from Schematic treats every symbol as new and adds a
        second footprint for it. For a multi-unit symbol KiCad links the footprint to the
        first unit the netlist lists, so this does too."""
        linked = set()
        for c in find_all(find(parse(open(net_path).read()), 'components'), 'comp'):
            ref = find(c, 'ref')[1]
            if ref not in self.fps:                # RV1 and U7: in the schematic, not on a board
                continue
            sheet = find(c, 'sheetpath')
            props = {find(p, 'name')[1]: (find(p, 'value') or [None, ''])[1] for p in find_all(c, 'property')}   # some have no value
            fp = self.fps[ref]
            fp.SetPath(pcbnew.KIID_PATH(find(sheet, 'tstamps')[1] + find(c, 'tstamps')[1]))
            fp.SetSheetname(find(sheet, 'names')[1])
            fp.SetSheetfile(props['Sheetfile'])
            linked.add(ref)
        if linked != set(self.fps):
            raise SystemExit(f'footprints without a schematic symbol: {sorted(set(self.fps) - linked)}')

    def name_unconnected(self, pin_name):
        """Put every unused pad on its own net, named as KiCad names an unconnected pin's net
        in the schematic, so the board passes KiCad's schematic parity check.
        pin_name(ref, number) gives the schematic symbol's pin name."""
        for ref, fp in self.fps.items():
            for p in fp.Pads():
                num = p.GetNumber()
                if num and not p.GetNetname():
                    name = pin_name(ref, num)
                    p.SetNet(self.net(f'unconnected-({ref}-{name}-Pad{num})' if name else f'unconnected-({ref}-Pad{num})'))

    def ref_at(self, ref, x, y, rot=0, size=1.0, layer=None):
        t = self.fps[ref].Reference()
        t.SetPosition(self.v(x, y))
        t.SetTextAngleDegrees(rot)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15 * size))
        if layer is not None:
            t.SetLayer(layer)

    def text(self, s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False, left=False):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetPosition(self.v(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm((0.2 if bold else 0.15) * size))
        t.SetTextAngleDegrees(rot)
        if left:
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        if layer in (pcbnew.B_SilkS, pcbnew.B_Fab):
            t.SetMirrored(True)
        self.board.Add(t)
        return t

    def pin_labels(self, ref, names, y, size=1.0, layer=pcbnew.F_SilkS):
        """Name every pad of a horizontal header: vertical text over each pad, its
        lower end at y. names maps pad number (str) to text."""
        for pad in self.fps[ref].Pads():
            x = pcbnew.ToMM(pad.GetPosition().x) - self.ox
            t = self.text(names[pad.GetNumber()], x, y, size, layer, rot=90)
            t.Move(pcbnew.VECTOR2I(0, mm(self.oy + y) - t.GetBoundingBox().GetBottom()))

    def silk_line(self, x1, y1, x2, y2, layer=pcbnew.F_SilkS, width=0.15):
        s = self._shape(pcbnew.SHAPE_T_SEGMENT, layer, width)
        s.SetStart(self.v(x1, y1))
        s.SetEnd(self.v(x2, y2))

    def _poly_zone(self, rect):
        z = pcbnew.ZONE(self.board)
        x1, y1, x2, y2 = rect
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            p = self.v(x, y)
            o.Append(p.x, p.y)
        self.board.Add(z)
        return z

    def ground_zone(self, net, layer, rect=None, clearance=0.3):
        z = self._poly_zone(rect or (0, 0, self.w, self.h))
        z.SetLayer(layer)
        z.SetNet(self.net(net))
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(0.25))
        z.SetThermalReliefGap(mm(0.5))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName(f'{net} {pcbnew.LayerName(layer)}')
        return z

    def keepout(self, rect, name):
        z = self._poly_zone(rect)
        z.SetIsRuleArea(True)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetZoneName(name)
        return z

    def track(self, net, layer, a, b, width):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(self.v(*a))
        t.SetEnd(self.v(*b))
        t.SetWidth(mm(width))
        t.SetLayer(layer)
        t.SetNet(self.net(net))
        self.board.Add(t)

    def via(self, net, p):
        v = pcbnew.PCB_VIA(self.board)
        self.board.Add(v)
        v.SetPosition(self.v(*p))
        v.SetWidth(mm(VIA_D))
        v.SetDrill(mm(VIA_DRILL))
        v.SetNet(self.net(net))

    def save(self, libs, rules=''):
        pcbnew.SaveBoard(self.path, self.board)
        d = os.path.dirname(self.path)
        rows = [f'  (lib (name "{LOCAL_LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/../epoch-clock.pretty")(options "")(descr "Epoch Clock"))']
        rows += [f'  (lib (name "{l}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{l}.pretty")(options "")(descr ""))'
                 for l in sorted(libs)]
        open(os.path.join(d, 'fp-lib-table'), 'w').write('(fp_lib_table\n  (version 7)\n' + '\n'.join(rows) + '\n)\n')
        base = os.path.splitext(self.path)[0]
        open(base + '.kicad_dru', 'w').write('(version 1)\n' + rules)


# ---------------------------------------------------------------- geometry
def dist_box(px, py, cx, cy, ang, hx, hy, r):
    """Distance from a point to a rounded box (half sizes hx, hy, corner radius r) rotated by ang degrees."""
    dx, dy = px - cx, py - cy
    if ang:
        a = math.radians(ang)
        c, s = math.cos(a), math.sin(a)
        dx, dy = dx * c - dy * s, dx * s + dy * c
    ex, ey = max(abs(dx) - hx, 0.0), max(abs(dy) - hy, 0.0)
    return math.hypot(ex, ey) - r


def dist_seg(px, py, x1, y1, x2, y2, hw):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy) - hw


def pad_shape(p, ox, oy):
    """(cx, cy, angle, hx, hy, r) of a pad's copper in board-local mm."""
    pos = p.GetPosition()
    cx, cy = tomm(pos.x) - ox, tomm(pos.y) - oy
    sz = p.GetSize(pcbnew.F_Cu)
    sx, sy = tomm(sz.x), tomm(sz.y)
    shape = p.GetShape(pcbnew.F_Cu)
    ang = p.GetOrientation().AsDegrees()
    if shape == pcbnew.PAD_SHAPE_CIRCLE:
        return cx, cy, 0.0, 0.0, 0.0, sx / 2
    if shape == pcbnew.PAD_SHAPE_OVAL:
        r = min(sx, sy) / 2
        return cx, cy, ang, max(sx / 2 - r, 0), max(sy / 2 - r, 0), r
    return cx, cy, ang, sx / 2, sy / 2, 0.0          # rect, roundrect (treated as sharp), others


# ---------------------------------------------------------------- router
class Router:
    def __init__(self, pcb, widths, keepouts=(), via_keepouts=()):
        """widths: {'sig': 0.3, 'pwr': 0.5} track widths per class."""
        self.pcb = pcb
        self.nx = int(math.floor(pcb.w / G + 1e-9)) + 1
        self.ny = int(math.floor(pcb.h / G + 1e-9)) + 1
        self.N = self.nx * self.ny
        self.width = dict(widths)
        self.hw = {c: w / 2 for c, w in widths.items()}
        self.hw['via'] = VIA_D / 2
        self.netid, self.netname = {}, []
        self.netpads = {}                          # net -> list of pad records
        self.tracks, self.vias = [], []            # committed routing: (net, layer, a, b, cls) / (net, (x, y))
        self.claims = {c: [array('i', [FREE]) * self.N, array('i', [FREE]) * self.N] for c in self.hw}
        self.drill = bytearray(self.N)             # 1 = a via drill here would be too close to another hole
        self.tht = {}                              # node -> net of THT pads covering it (layer change without via)
        self.keepouts = list(keepouts)
        self._static(via_keepouts)
        self.base = ({c: [array('i', a[0]), array('i', a[1])] for c, a in self.claims.items()}, bytearray(self.drill))

    def node(self, ix, iy):
        return iy * self.nx + ix

    def xy(self, k):
        return (k % self.nx) * G, (k // self.nx) * G

    def nid(self, name):
        if name not in self.netid:
            self.netid[name] = len(self.netname)
            self.netname.append(name)
        return self.netid[name]

    def _mark(self, net, layers, bbox, dist, extra=0.0, classes=None):
        x0, y0, x1, y1 = bbox
        nx = self.nx
        for c in (classes or self.hw):
            T = CLEARANCE + self.hw[c] + (0.02 if c == 'via' else MARGIN) + extra
            ix0, ix1 = max(0, int(math.floor((x0 - T) / G))), min(nx - 1, int(math.ceil((x1 + T) / G)))
            iy0, iy1 = max(0, int(math.floor((y0 - T) / G))), min(self.ny - 1, int(math.ceil((y1 + T) / G)))
            arrs = [self.claims[c][L] for L in layers]
            for iy in range(iy0, iy1 + 1):
                y = iy * G
                for ix in range(ix0, ix1 + 1):
                    if dist(ix * G, y) < T:
                        k = iy * nx + ix
                        for arr in arrs:
                            cur = arr[k]
                            if cur == FREE:
                                arr[k] = net
                            elif cur != net:
                                arr[k] = BLOCK

    def _block_drill(self, cx, cy, r):
        lim = r + HOLE_CLEARANCE + VIA_DRILL / 2 + 0.02
        for iy in range(max(0, int((cy - lim) / G)), min(self.ny - 1, int((cy + lim) / G) + 1) + 1):
            for ix in range(max(0, int((cx - lim) / G)), min(self.nx - 1, int((cx + lim) / G) + 1) + 1):
                if math.hypot(ix * G - cx, iy * G - cy) < lim:
                    self.drill[iy * self.nx + ix] = 1

    def _static(self, via_keepouts):
        pcb, nx = self.pcb, self.nx
        # Board edge.
        for c, hw in self.hw.items():
            lim = EDGE_CLEARANCE + hw + MARGIN
            for L in (0, 1):
                arr = self.claims[c][L]
                for iy in range(self.ny):
                    for ix in range(nx):
                        x, y = ix * G, iy * G
                        if min(x, y, pcb.w - x, pcb.h - y) < lim:
                            arr[iy * nx + ix] = BLOCK
        # Keep-out rectangles.
        for (x1, y1, x2, y2) in self.keepouts:
            for c, hw in self.hw.items():
                m = hw + MARGIN
                for L in (0, 1):
                    arr = self.claims[c][L]
                    for iy in range(self.ny):
                        for ix in range(nx):
                            if x1 - m < ix * G < x2 + m and y1 - m < iy * G < y2 + m:
                                arr[iy * nx + ix] = BLOCK
        for (x1, y1, x2, y2) in via_keepouts:
            for iy in range(self.ny):
                for ix in range(nx):
                    if x1 <= ix * G <= x2 and y1 <= iy * G <= y2:
                        self.drill[iy * nx + ix] = 1
        # Pads and holes.
        for fp in pcb.board.GetFootprints():
            for p in fp.Pads():
                attr = p.GetAttribute()
                drill = p.GetDrillSize()
                cx, cy, ang, hx, hy, r = pad_shape(p, pcb.ox, pcb.oy)
                if attr == pcbnew.PAD_ATTRIB_NPTH:
                    rr = tomm(drill.x) / 2
                    self._mark(BLOCK, (0, 1), (cx - rr, cy - rr, cx + rr, cy + rr),
                               lambda x, y, cx=cx, cy=cy, rr=rr: math.hypot(x - cx, y - cy) - rr,
                               extra=HOLE_CLEARANCE - CLEARANCE)
                    self._block_drill(cx, cy, rr)
                    continue
                name = p.GetNetname()
                net = self.nid(name) if name else BLOCK
                layers = (0, 1) if attr == pcbnew.PAD_ATTRIB_PTH else ((0,) if p.IsOnLayer(pcbnew.F_Cu) else (1,))
                ext = max(hx, hy) + r
                dist = lambda x, y, s=(cx, cy, ang, hx, hy, r): dist_box(x, y, *s)
                self._mark(net, layers, (cx - ext, cy - ext, cx + ext, cy + ext), dist)
                if attr == pcbnew.PAD_ATTRIB_PTH:
                    self._block_drill(cx, cy, tomm(drill.x) / 2)
                if net == BLOCK:
                    continue
                # Terminal nodes: well inside the pad's copper.
                terms = []
                for lim in (-0.15, 0.0, 0.3):
                    for iy in range(max(0, int((cy - ext) / G)), min(self.ny - 1, int((cy + ext) / G) + 1) + 1):
                        for ix in range(max(0, int((cx - ext) / G)), min(nx - 1, int((cx + ext) / G) + 1) + 1):
                            if dist(ix * G, iy * G) <= lim:
                                terms.append(iy * nx + ix)
                    if terms:
                        break
                rec = dict(ref=fp.GetReference(), num=p.GetNumber(), layers=layers, terms=terms, c=(cx, cy))
                self.netpads.setdefault(name, []).append(rec)
                if len(layers) == 2:
                    for k in terms:
                        self.tht[k] = net

    def reset(self):
        claims, drill = self.base
        self.claims = {c: [array('i', a[0]), array('i', a[1])] for c, a in claims.items()}
        self.drill = bytearray(drill)
        self.tracks, self.vias = [], []

    # ---------------------------------------------------------------- search
    def _search(self, net, cls, sources, targets):
        nx, ny, N = self.nx, self.ny, self.N
        cl = self.claims[cls]
        vc = self.claims['via']
        drill, tht = self.drill, self.tht
        txs = [k % nx for _, k in targets]
        tys = [k // nx for _, k in targets]
        bx0, bx1, by0, by1 = min(txs), max(txs), min(tys), max(tys)

        def h(k):
            x, y = k % nx, k // nx
            return max(bx0 - x, 0, x - bx1) + max(by0 - y, 0, y - by1)

        best = {}
        parent = {}
        heap = []
        for L, k in sources:
            s = (L * N + k) * 5 + 4
            best[s] = 0.0
            parent[s] = None
            heapq.heappush(heap, (h(k), 0.0, s))
        steps = ((1, 0), (-1, 1), (nx, 2), (-nx, 3))
        while heap:
            f, g, s = heapq.heappop(heap)
            if g > best.get(s, 1e18):
                continue
            d = s % 5
            lk = s // 5
            L, k = divmod(lk, N)
            if (L, k) in targets:
                path = []
                while s is not None:
                    lk = s // 5
                    path.append(divmod(lk, N))
                    s = parent[s]
                return path[::-1]
            x = k % nx
            arr = cl[L]
            for step, nd in steps:
                if (nd == 0 and x == nx - 1) or (nd == 1 and x == 0):
                    continue
                nk = k + step
                if nk < 0 or nk >= N:
                    continue
                c = arr[nk]
                if c != FREE and c != net:
                    continue
                cost = 1.0
                if (L == 0) != (nd < 2):
                    cost += AGAINST_COST
                if d != 4 and d != nd:
                    cost += TURN_COST
                ng = g + cost
                ns = (L * N + nk) * 5 + nd
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    parent[ns] = s
                    heapq.heappush(heap, (ng + h(nk), ng, ns))
            # Change layer.
            oL = 1 - L
            oc = cl[oL][k]
            if oc != FREE and oc != net:
                continue
            if tht.get(k) == net:
                cost = 0.2
            else:
                v0, v1 = vc[0][k], vc[1][k]
                if drill[k] or (v0 != FREE and v0 != net) or (v1 != FREE and v1 != net):
                    continue
                cost = VIA_COST
            ng = g + cost
            ns = (oL * N + k) * 5 + d
            if ng < best.get(ns, 1e18):
                best[ns] = ng
                parent[ns] = s
                heapq.heappush(heap, (ng + h(k), ng, ns))
        return None

    def _commit(self, name, net, cls, path):
        hw = self.hw[cls]
        runs = []                                   # (layer, [nodes]) without layer changes
        for L, k in path:
            if runs and runs[-1][0] == L:
                runs[-1][1].append(k)
            else:
                if runs and runs[-1][1][-1] == k and self.tht.get(k) != net:
                    self._add_via(name, net, k)
                runs.append((L, [k]))
        for L, ks in runs:
            pts = [self.xy(k) for k in ks]
            # Keep only the corners.
            corners = [pts[0]]
            for i in range(1, len(pts) - 1):
                a, b, c = corners[-1], pts[i], pts[i + 1]
                if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
                    corners.append(b)
            if len(pts) > 1:
                corners.append(pts[-1])
            for a, b in zip(corners, corners[1:]):
                self.tracks.append((name, L, a, b, cls))
                ext = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
                self._mark(net, (L,), (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])),
                           lambda x, y, a=a, b=b: dist_seg(x, y, a[0], a[1], b[0], b[1], hw))

    def _add_via(self, name, net, k):
        x, y = self.xy(k)
        self.vias.append((name, (x, y)))
        r = VIA_D / 2
        self._mark(net, (0, 1), (x - r, y - r, x + r, y + r), lambda px, py: math.hypot(px - x, py - y) - r)
        self._block_drill(x, y, VIA_DRILL / 2)

    def route_net(self, name, cls, best_effort=False):
        net = self.netid[name]
        pads = self.netpads.get(name, [])
        if len(pads) < 2:
            return True, []
        # Start from the pad nearest the net's centre.
        mx = sum(p['c'][0] for p in pads) / len(pads)
        my = sum(p['c'][1] for p in pads) / len(pads)
        order = sorted(range(len(pads)), key=lambda i: math.hypot(pads[i]['c'][0] - mx, pads[i]['c'][1] - my))
        done = {order[0]}
        tree = set((L, k) for L in pads[order[0]]['layers'] for k in pads[order[0]]['terms'])
        failed = []
        while len(done) + len(failed) < len(pads):
            targets = {}
            for i, p in enumerate(pads):
                if i not in done and i not in failed:
                    for L in p['layers']:
                        for k in p['terms']:
                            targets[(L, k)] = i
            path = self._search(net, cls, list(tree), targets)
            if path is None:
                if not best_effort:
                    return False, [pads[i] for i in targets.values()]
                # Give up on the pad nearest the tree and keep going.
                rest = sorted(set(targets.values()))
                failed.append(rest[0])
                continue
            self._commit(name, net, cls, path)
            for L, k in path:
                tree.add((L, k))
                if self.tht.get(k) == net:
                    tree.add((1 - L, k))
            for i, p in enumerate(pads):
                if i in done:
                    continue
                if any((L, k) in tree for L in p['layers'] for k in p['terms']):
                    done.add(i)
                    tree.update((L, k) for L in p['layers'] for k in p['terms'])
        return True, [pads[i] for i in failed]

    def route_all(self, plan, tries=12, log=print):
        """plan: list of (net, class, best_effort). Retries with failed nets moved to the front."""
        order = list(plan)
        for attempt in range(tries):
            self.reset()
            failed, partial = [], {}
            for name, cls, be in order:
                ok, missing = self.route_net(name, cls, be)
                if not ok:
                    failed.append((name, cls, be))
                elif missing:
                    partial[name] = missing
            log(f'attempt {attempt + 1}: {len(order) - len(failed)}/{len(order)} nets routed'
                + (f', failed: {[f[0] for f in failed]}' if failed else '')
                + (f', partial: {sorted(partial)}' if partial else ''))
            if not failed:
                return True, partial
            order = failed + [p for p in order if p not in failed]
        return False, partial

    def emit(self):
        layers = (pcbnew.F_Cu, pcbnew.B_Cu)
        for name, L, a, b, cls in self.tracks:
            self.pcb.track(name, layers[L], a, b, self.width[cls])
        for name, p in self.vias:
            self.pcb.via(name, p)

    def stitch(self, name, pitch=8, clear=3):
        """GND vias on a coarse grid wherever both layers are free around them."""
        net = self.netid[name]
        nx, n = self.nx, 0
        vc = self.claims['via']
        sig = self.claims[min(self.hw, key=lambda c: self.hw[c] if c != 'via' else 9)]
        for iy in range(clear, self.ny - clear, pitch):
            for ix in range(clear, nx - clear, pitch):
                ok = True
                for jy in range(iy - clear, iy + clear + 1):
                    for jx in range(ix - clear, ix + clear + 1):
                        j = jy * nx + jx
                        if sig[0][j] not in (FREE, net) or sig[1][j] not in (FREE, net):
                            ok = False
                k = iy * nx + ix
                if ok and not self.drill[k] and vc[0][k] in (FREE, net) and vc[1][k] in (FREE, net):
                    self._add_via(name, net, k)
                    n += 1
        return n
