# /// script
# requires-python = ">=3.10"
# dependencies = ["manifold3d", "numpy"]
# ///
"""
3D-printable mounts for the Epoch Clock's two circuit boards. Run with

    uv run enclosure/mounts/mounts.py

which writes the STL files next to this script.

main-board-mount.stl
    One frame with four posts that the main board screws onto. Glue it to the
    enclosure floor. Each post has a hex pocket in its underside for an M3 nut, which
    is trapped once the frame is glued down. The board then takes M3 x 10 low-head
    screws (DIN 7984) from above.

display-mount.stl
    Four flat pads, one per corner hole of the display board, to glue to the inside of
    the front panel. They come joined by thin tabs, as one part: cut them apart. Each
    pad holds an M3 x 12 hex-head bolt with its head in a hex pocket on the glue side,
    so the thread sticks out towards the board. The board rides on the four studs
    between two nuts. The nut in front of the board sets how far
    the displays stick out, so their faces can be brought flush with the panel.

All sizes are in millimetres. Board positions are copied from
tscircuit/main.circuit.tsx and tscircuit/display.circuit.tsx, measured from the
board's top-left corner with y pointing down, as there.
"""
import math
import struct
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

OUT = Path(__file__).parent
SEG = 64  # segments in a full circle

# ---------------------------------------------------------------- hardware
M3_CLEAR = 3.4  # hole the screw passes through freely
# Clearances suit JLC3DP's tolerances (SLA resin +-0.2 mm, MJF nylon +-0.3 mm). A hex
# pocket 0.4 mm over size still stops a nut turning: its corners are 6.0 mm or more apart.
NUT_AF = 5.5 + 0.4  # M3 nut across flats, plus print clearance: standard (DIN 934) or thin (DIN 439)
HEX_HEAD_AF = 5.5 + 0.4  # M3 hex-head bolt (ISO 4017) across flats; also takes a 5.7 mm button head
HEX_HEAD_H = 2.12  # JLCMC ESLA-S2 M3 (K); ISO 4017 allows up to 2.125

# ---------------------------------------------------------------- the boards
PCB_T = 1.6
MAIN_W, MAIN_H = 66.35, 49.5
MAIN_HOLES = [(4, 4), (MAIN_W - 4, 4), (4, MAIN_H - 4), (MAIN_W - 4.5, MAIN_H - 3.5)]
DISP_W, DISP_H = 141.4, 44.7
DISP_HOLES = [(3.5, 3.5), (DISP_W - 3.5, 3.5), (3.5, DISP_H - 3.5), (DISP_W - 3.5, DISP_H - 3.5)]


def hexagon(af: float) -> CrossSection:
    """A hexagon `af` across flats, flats parallel to x."""
    return CrossSection.circle(af / math.sqrt(3), 6).rotate(30)


def cyl(h: float, r: float, r2: float | None = None, z: float = 0) -> Manifold:
    return Manifold.cylinder(h, r, r if r2 is None else r2, SEG).translate((0, 0, z))


def rounded_rect(x0: float, y0: float, x1: float, y1: float, r: float) -> CrossSection:
    return (
        CrossSection.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r))
        .translate((x0 + r, y0 + r))
        .offset(r, JoinType.Round, quality=SEG)
    )


# ---------------------------------------------------------------- main board
# The board sits POST_H above the floor, high enough that the solder joints and lead
# ends on its underside (up to about 2.5 mm) stay well clear of the frame's rails.
#
# The nut drops to the floor of its pocket until the screw catches it, then the screw
# pulls it up against the pocket's ceiling. With an M3 x 10 screw (DIN 7984) the tip
# stops 0.6 mm above the floor: it meets a 1.8 mm thin nut lying on the floor 1.2 mm
# (over two turns) before the head seats, and a 2.4 mm nut 1.8 mm before. Pulled up,
# either nut is then threaded along its whole height. A 2.5 mm deep pocket takes both.
POST_H = 9.0
POST_R_BASE = 5.0  # wide at the bottom, around the nut
POST_R_TOP = 3.0  # narrow where it meets the board: the nearest pads are 4.2 mm from a hole
POST_NECK = 6.0  # height where the narrow top part starts
NUT_CEILING = 2.5  # the nut is pulled up against this
RAIL_W, RAIL_H = 5.0, 2.0


def main_board_mount() -> Manifold:
    # Seen from above, as the board's top side: x right, y up.
    posts = [(x, MAIN_H - y) for x, y in MAIN_HOLES]
    body = []
    for x, y in posts:
        post = (
            cyl(POST_NECK - 1.5, POST_R_BASE)
            + cyl(1.5, POST_R_BASE, POST_R_TOP, POST_NECK - 1.5)  # 45-ish degree taper, no overhang
            + cyl(POST_H - POST_NECK, POST_R_TOP, z=POST_NECK)
        )
        body.append(post.translate((x, y, 0)))
    # Rails round the four sides.
    order = [posts[0], posts[1], posts[3], posts[2]]  # around the rectangle
    for (x0, y0), (x1, y1) in zip(order, order[1:] + order[:1]):
        length = math.hypot(x1 - x0, y1 - y0)
        angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
        rail = (
            Manifold.cube((length, RAIL_W, RAIL_H))
            .translate((0, -RAIL_W / 2, 0))
            .rotate((0, 0, angle))
            .translate((x0, y0, 0))
        )
        body.append(rail)
    frame = Manifold.batch_boolean(body, OpType.Add)
    for x, y in posts:
        hole = cyl(POST_H + 2, M3_CLEAR / 2, z=-1)
        nut = hexagon(NUT_AF).extrude(NUT_CEILING + 1).translate((0, 0, -1))
        frame = frame - (hole + nut).translate((x, y, 0))
    return frame


# ---------------------------------------------------------------- display board
# The displays are 8 mm deep (XLITX 5641AS / 5261AS datasheets) and sit flat on the
# board. For their faces to be flush with the outside of a panel t thick, the board's
# front sits 8 - t from the panel's inside: 5 to 7 mm for a 1-3 mm panel.
PAD_CAP = 0.8  # plastic between the bolt head and the nut in front of the board: JLC3DP's SLA minimum
PAD_T = HEX_HEAD_H + 0.1 + PAD_CAP  # 3.02
# Pad outline round each hole. It reaches 7.5 mm towards the middle of the board but
# only 4.5 mm towards the enclosure's side wall (the board's edge is 2.8 mm from it),
# and stays clear of the displays: 5.6 mm above the top holes, 2.1 mm below the
# bottom ones.
PAD = (-4.5, -5.5, 7.5, 5.5)
PAD_R = 2.0
# The four pads come as one part, for services that charge per part (JLC3DP), joined
# in a 2 x 2 grid by thin tabs that a knife or flush cutters go through. The tabs sit
# mid-height on the pads' sides, so cutting them leaves the glue face and the face
# towards the board untouched.
GAP = 2.0  # between neighbouring pads
TAB_W, TAB_T = 1.2, 1.0  # tab width, and thickness (z)
TAB_Z = (PAD_T - TAB_T) / 2


def display_pad() -> Manifold:
    """One pad, glue side down (z = 0), the hole at the origin, the long side to +x."""
    pad = rounded_rect(*PAD, PAD_R).extrude(PAD_T)
    head = hexagon(HEX_HEAD_AF).extrude(HEX_HEAD_H + 0.1 + 1).translate((0, 0, -1))
    hole = cyl(PAD_T + 2, M3_CLEAR / 2, z=-1)
    return pad - head - hole


def tab(x0: float, y0: float, x1: float, y1: float) -> Manifold:
    return Manifold.cube((x1 - x0, y1 - y0, TAB_T)).translate((x0, y0, TAB_Z))


def display_mount() -> Manifold:
    """Four identical pads in a 2 x 2 grid, joined by four tabs. Turned half round, a
    pad suits the other side of the board, so the same pad fits every corner."""
    w, h = PAD[2] - PAD[0], PAD[3] - PAD[1]
    px, py = w + GAP, h + GAP  # grid pitch
    xc = (PAD[0] + PAD[2]) / 2  # the pad's middle, 1.5 mm from its hole
    yc = (PAD[1] + PAD[3]) / 2
    m = 0.5  # how far a tab reaches into each pad
    parts = [display_pad().translate((i * px, j * py, 0)) for i in range(2) for j in range(2)]
    for j in range(2):  # across the gap between the columns
        parts.append(tab(PAD[2] - m, j * py + yc - TAB_W / 2, px + PAD[0] + m, j * py + yc + TAB_W / 2))
    for i in range(2):  # across the gap between the rows
        parts.append(tab(i * px + xc - TAB_W / 2, PAD[3] - m, i * px + xc + TAB_W / 2, py + PAD[1] + m))
    return Manifold.batch_boolean(parts, OpType.Add)


# ---------------------------------------------------------------- output
def write_stl(m: Manifold, path: Path) -> None:
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    with open(path, "wb") as f:
        f.write(b"Epoch Clock mount".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
        rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
        f.write(rec.tobytes())


if __name__ == "__main__":
    for name, part in [("main-board-mount", main_board_mount()), ("display-mount", display_mount())]:
        assert part.status().name == "NoError", part.status()
        lo, hi = np.array(part.bounding_box()[:3]), np.array(part.bounding_box()[3:])
        write_stl(part, OUT / f"{name}.stl")
        size = " x ".join(f"{s:.1f}" for s in hi - lo)
        print(f"{name}.stl: {size} mm, {part.volume() / 1000:.1f} cm3, genus {part.genus()}")
