import { Fragment } from "react"
import { label } from "./connectors"

type At = (x: number, y: number) => { pcbX: number; pcbY: number }
type Layer = "top" | "bottom"

/** Silkscreen helpers that take positions in the board's KiCad coordinates (see layout.ts). */
export const silkscreen = (at: At) => ({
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
        <Fragment key={n}>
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
