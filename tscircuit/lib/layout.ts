/**
 * Positions are written as KiCad writes them: millimetres from the board's top-left
 * corner, y pointing down, mostly in steps of a 0.635 mm grid. tscircuit measures from the board's centre with
 * y pointing up; `placer` converts.
 *
 * A footprint's position is its pad 1, as in KiCad, and rotations carry over unchanged:
 * KiCad's -90 is pcbRotation 270. On the back, tscircuit doesn't mirror the footprint
 * the way KiCad does, so a part KiCad flips at angle a sits at 360 - a here.
 */
export const G = 0.635
export const g = (n: number) => n * G

export const placer = (W: number, H: number) => (x: number, y: number) => ({
  pcbX: x - W / 2,
  pcbY: H / 2 - y,
})

type At = ReturnType<typeof placer>
const KICAD_TEXT = "& footprint[src^='kicad:'] silkscreentext"

/**
 * pcbSx that moves a part's reference designator to (x, y), like pcbkit's ref_at.
 * pcbSx positions are in the footprint's own frame, so the offset from the part's
 * origin is turned back by its rotation. The text keeps the part's rotation. The
 * default selector suits KiCad library footprints, whose only silkscreen text is the
 * reference. (It has no effect on the footprints of footprints.tsx, which place their
 * own reference.) Set `bottom` for a part on the back.
 */
export const refAt = (
  at: At,
  part: { x: number; y: number; rot?: number; bottom?: boolean },
  x: number,
  y: number,
  size = 1,
) => {
  const a = at(part.x, part.y), b = at(x, y)
  const dx = b.pcbX - a.pcbX, dy = b.pcbY - a.pcbY
  const r = (-(part.rot ?? 0) * Math.PI) / 180
  const round = (v: number) => Math.round(v * 1000) / 1000
  // A part on the back is mirrored left to right in its own frame, then turned.
  const mirror = part.bottom ? -1 : 1
  return {
    [KICAD_TEXT]: {
      pcbX: round(mirror * (dx * Math.cos(r) - dy * Math.sin(r))),
      pcbY: round(dx * Math.sin(r) + dy * Math.cos(r)),
      fontSize: size,
    },
  }
}

/** pcbSx that hides a KiCad library footprint's reference designator. */
export const hideRef = { [KICAD_TEXT]: { visibility: "hidden" as const } }
