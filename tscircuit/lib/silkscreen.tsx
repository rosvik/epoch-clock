import { Fragment } from "react"
import { label } from "./connectors"

type At = (x: number, y: number) => { pcbX: number; pcbY: number }
type Layer = "top" | "bottom"

/** Silkscreen helpers that take positions in the board's KiCad coordinates (see layout.ts). */
export const silkscreen = (at: At) => ({
  /**
   * A DO-41 diode's outline, as KiCad's Diode_THT footprint draws it: body, leads, cathode
   * band, a K by the cathode pad, and the reference above (or, for a diode turned round,
   * below) the body. (x, y) is the cathode pad; dir is +1 when the anode lies to its right.
   * The diodes use tscircuit's axial footprint, which draws none of this (see parts.tsx).
   */
  Diode: (p: { name: string; x: number; y: number; dir: 1 | -1 }) => {
    const X = (d: number) => p.x + p.dir * d
    const path = (pts: [number, number][]) => (
      <silkscreenpath strokeWidth={0.12} route={pts.map(([d, dy]) => {
        const q = at(X(d), p.y + dy)
        return { x: q.pcbX, y: q.pcbY }
      })} />
    )
    const side = p.dir === 1 ? -1 : 1 // text above the body for a diode facing right
    return (
      <>
        {path([[2.36, -1.47], [7.8, -1.47], [7.8, 1.47], [2.36, 1.47], [2.36, -1.47]])}
        {path([[1.34, 0], [2.36, 0]])}
        {path([[7.8, 0], [8.82, 0]])}
        {[3.14, 3.26, 3.38].map((d) => <Fragment key={d}>{path([[d, -1.47], [d, 1.47]])}</Fragment>)}
        <silkscreentext text="K" {...at(p.x, p.y + side * 2.1)} fontSize={1} />
        <silkscreentext text={p.name} {...at(X(5.08), p.y + side * 2.47)} fontSize={1} />
      </>
    )
  },
  /** Text centred at (x, y). */
  Text: (p: { text: string; x: number; y: number; size?: number; layer?: Layer }) => (
    <silkscreentext text={p.text} {...at(p.x, p.y)} fontSize={p.size ?? 1} layer={p.layer ?? "top"} />
  ),
  /**
   * Vertical labels over a cable header's pins, their lower ends at y. Dupont plugs have
   * no key, so every cable pin is named. step is the pitch from pin 1 onwards: negative
   * for a header on the back, whose pins run right to left seen from the front.
   */
  PinLabels: (p: { x1: number; y: number; nets: readonly string[]; step?: number; layer?: Layer }) => (
    <>
      {p.nets.map((n, i) => (
        <Fragment key={i}>
          <silkscreentext text={label(n)} {...at(p.x1 + i * (p.step ?? 2.54), p.y)}
            // tscircuit mirrors back-side text so that at 90 degrees it would run down
            // over the pins; at 270 it runs up from y, as on the front.
            pcbRotation={p.layer === "bottom" ? 270 : 90}
            anchorAlignment="center_left" fontSize={1} layer={p.layer ?? "top"} />
        </Fragment>
      ))}
    </>
  ),
})
