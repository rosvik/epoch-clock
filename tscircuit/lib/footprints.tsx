/**
 * The footprints KiCad's library lacks (NodeMCU, 5261AS), and KiCad's CC56-12 for the
 * 5641AS with a tighter courtyard.
 *
 * Coordinates are the footprint's own, in mm with y pointing up: KiCad's with y negated.
 * Each footprint's origin is its pad 1, as in KiCad. (tscircuit can import .kicad_mod
 * files, but it turns their text into reference designators and doesn't rotate their
 * fab outlines, so these are written out instead.)
 */
import { Fragment } from "react"
import { NODEMCU_LEFT, NODEMCU_RIGHT } from "./connectors"

const box = (x0: number, y0: number, x1: number, y1: number) => [
  { x: x0, y: y0 }, { x: x1, y: y0 }, { x: x1, y: y1 }, { x: x0, y: y1 }, { x: x0, y: y0 },
]

// ---------------------------------------------------------------- NodeMCU
const ROW = 27.94 // 1.1 in between the header rows
const FIRST_PIN = 10.5 // USB end of the NodeMCU board to the first pin (measured from a photo, about +-1 mm)
const NB_LEN = 58.0, NB_W = 31.0
const NX0 = -FIRST_PIN, NX1 = -FIRST_PIN + NB_LEN // USB end, antenna end
const NY0 = -(NB_W - ROW) / 2, NY1 = ROW + (NB_W - ROW) / 2
const SILK_END = 14 * 2.54 + 1.27 // the outline stops level with the headers' ends

/**
 * NodeMCU LoLin V3 (ESP-12E, CH340) on two 1x15 female headers, rows 27.94 mm apart,
 * USB toward -x. Pads 1-15 run left to right along the bottom row, 16-30 along the top.
 */
export const NodeMCUFootprint = (
  // The USB cable plugs in from the -x end.
  <footprint insertionDirection="from_left">
    {NODEMCU_LEFT.map((name, i) => (
      <Fragment key={`l${i}`}>
        <platedhole portHints={[String(i + 1)]} pcbX={i * 2.54} pcbY={0} holeDiameter={1}
          {...(i === 0
            ? { shape: "circular_hole_with_rect_pad", rectPadWidth: 1.7, rectPadHeight: 1.7 }
            : { shape: "circle", outerDiameter: 1.7 })} />
      </Fragment>
    ))}
    {NODEMCU_RIGHT.map((name, i) => (
      <Fragment key={`r${i}`}>
        <platedhole portHints={[String(i + 16)]} pcbX={i * 2.54} pcbY={ROW} shape="circle"
          holeDiameter={1} outerDiameter={1.7} />
      </Fragment>
    ))}
    {/* Pin names between the rows, as printed on the NodeMCU */}
    {NODEMCU_LEFT.map((name, i) => (
      <Fragment key={`tl${i}`}>
        <silkscreentext text={name} pcbX={i * 2.54} pcbY={2.6} pcbRotation={90}
          anchorAlignment="center_left" fontSize={1} />
      </Fragment>
    ))}
    {NODEMCU_RIGHT.map((name, i) => (
      <Fragment key={`tr${i}`}>
        <silkscreentext text={name} pcbX={i * 2.54} pcbY={ROW - 2.6} pcbRotation={90}
          anchorAlignment="center_right" fontSize={1} />
      </Fragment>
    ))}
    {/* Outline along both sides, from the USB end to just past the headers: the antenna
        end overhangs the main board's bottom edge. */}
    {[NY0 - 0.12, NY1 + 0.12].map((y, i) => (
      <Fragment key={`o${i}`}>
        <silkscreenpath strokeWidth={0.12} route={[{ x: NX0 + 1, y }, { x: SILK_END, y }]} />
      </Fragment>
    ))}
    {/* Female header strips */}
    <silkscreenpath strokeWidth={0.12} route={box(-1.27, -1.27, 14 * 2.54 + 1.27, 1.27)} />
    <silkscreenpath strokeWidth={0.12} route={box(-1.27, ROW - 1.27, 14 * 2.54 + 1.27, ROW + 1.27)} />
    {/* Micro-USB socket, which overhangs the board end by about 1 mm */}
    <silkscreenpath strokeWidth={0.12} route={box(NX0 + 1, ROW / 2 - 4, NX0 + 5, ROW / 2 + 4)} />
    <silkscreentext text="USB" pcbX={NX0 + 3} pcbY={ROW / 2} pcbRotation={90} fontSize={1} />
    <silkscreentext text="{NAME}" pcbX={-3.5} pcbY={ROW / 2 + 6} fontSize={1.2} />
    <fabricationnotepath strokeWidth={0.1} route={box(NX0, NY0, NX1, NY1)} />
    {/* Courtyards round the header strips only. The NodeMCU's board sits about 11 mm up,
        on its headers, so low parts fit under it, between the strips. */}
    <courtyardrect pcbX={7 * 2.54} pcbY={0} width={14 * 2.54 + 3.5} height={3.5} />
    <courtyardrect pcbX={7 * 2.54} pcbY={ROW} width={14 * 2.54 + 3.5} height={3.5} />
  </footprint>
)

// ---------------------------------------------------------------- DIP sockets
/**
 * KiCad's DIP-n_W7.62mm_Socket_LongPads, written out: imported from KiCad's library,
 * its outer outline comes in as a fab rectangle that tscircuit 0.0.3346 doesn't turn
 * with the part, so a chip turned 90 degrees showed a second outline across the first.
 * Pin 1 at the origin, pins 1 to n/2 down the left row, the rest up the right; the notch
 * at the pin-1 end. The reference stands in the middle, along the chip, turned by
 * refRotation in the footprint's own frame.
 */
export const dipSocketFootprint = (n: number, refRotation = 90) => {
  const half = n / 2, L = (half - 1) * 2.54
  const pt = (x: number, y: number) => ({ x, y: -y }) // KiCad's y points down
  const path = (pts: [number, number][]) => pts.map(([x, y]) => pt(x, y))
  const pin = (i: number) => (i < half ? [0, i * 2.54] : [7.62, (n - 1 - i) * 2.54])
  // The notch: a half circle of radius 1 into the body, from (4.81, -1.33) to (2.81, -1.33)
  const notch = Array.from({ length: 13 }, (_, k) => {
    const a = (k / 12) * Math.PI
    return pt(3.81 + Math.cos(a), -1.33 + Math.sin(a))
  })
  return (
    <footprint>
      {Array.from({ length: n }, (_, i) => {
        const [x, y] = pin(i)
        return (
          <Fragment key={i}>
            {i === 0 ? (
              <platedhole portHints={["1"]} pcbX={x} pcbY={-y} shape="circular_hole_with_rect_pad"
                holeDiameter={0.8} rectPadWidth={2.4} rectPadHeight={1.6} rectBorderRadius={0.25}
                holeOffsetX={0} holeOffsetY={0} />
            ) : (
              <platedhole portHints={[String(i + 1)]} pcbX={x} pcbY={-y} shape="pill"
                outerWidth={2.4} outerHeight={1.6} holeWidth={0.8} holeHeight={0.8} />
            )}
          </Fragment>
        )
      })}
      {/* The chip's outline with its notch, and the socket's */}
      <silkscreenpath strokeWidth={0.12} route={[
        ...path([[2.81, -1.33], [1.56, -1.33], [1.56, L + 1.33], [6.06, L + 1.33], [6.06, -1.33], [4.81, -1.33]]),
        ...notch,
      ]} />
      <silkscreenpath strokeWidth={0.12} route={path([[-1.44, -1.39], [9.06, -1.39], [9.06, L + 1.39], [-1.44, L + 1.39], [-1.44, -1.39]])} />
      <silkscreentext text="{NAME}" pcbX={3.81} pcbY={-L / 2} pcbRotation={refRotation} fontSize={1.2} />
      <fabricationnotepath strokeWidth={0.1} route={path([[1.635, -1.27], [6.985, -1.27], [6.985, L + 1.27], [0.635, L + 1.27], [0.635, -0.27], [1.635, -1.27]])} />
      <courtyardoutline outline={path([[-1.52, -1.58], [9.14, -1.58], [9.14, L + 1.59], [-1.52, L + 1.59]])} />
    </footprint>
  )
}

// ---------------------------------------------------------------- 5261AS
const DCX = 2 * 2.54, DCY = 15.24 / 2 // body centre
const BX0 = DCX - 12.5, BX1 = DCX + 12.5, BY0 = DCY - 9.5, BY1 = DCY + 9.5

/**
 * XLITX 5261AS, 0.56 in two-digit display, 10-pin version, seen from the front. Body
 * 25.0 x 19.0 mm, pin rows 15.24 mm apart, 2.54 mm pitch (xlitx.com/datasheet/5261AS.pdf).
 * Bottom row pins 1-5 left to right, top row pins 10-6 left to right.
 */
export const Display5261Footprint = (
  <footprint>
    {[0, 1, 2, 3, 4].map((i) => (
      <Fragment key={`b${i}`}>
        <platedhole portHints={[String(i + 1)]} pcbX={i * 2.54} pcbY={0} holeDiameter={1}
          {...(i === 0
            ? { shape: "circular_hole_with_rect_pad", rectPadWidth: 1.5, rectPadHeight: 1.5 }
            : { shape: "circle", outerDiameter: 1.5 })} />
      </Fragment>
    ))}
    {[0, 1, 2, 3, 4].map((i) => (
      <Fragment key={`t${i}`}>
        <platedhole portHints={[String(10 - i)]} pcbX={i * 2.54} pcbY={15.24} shape="circle"
          holeDiameter={1} outerDiameter={1.5} />
      </Fragment>
    ))}
    <silkscreenpath strokeWidth={0.12} route={box(BX0 - 0.12, BY0 - 0.12, BX1 + 0.12, BY1 + 0.12)} />
    {/* Pin 1 mark below the body */}
    <silkscreenpath strokeWidth={0.2} route={[{ x: -1.2, y: BY0 - 0.5 }, { x: 1.2, y: BY0 - 0.5 }]} />
    {/* Reference below the pins, where display_board.py puts it: 3.6 mm under pin 1's row, 10 mm from the board edge */}
    <silkscreentext text="{NAME}" pcbX={10 - (19.685 - 5.08)} pcbY={-3.6} fontSize={1} />
    <fabricationnotepath strokeWidth={0.1} route={box(BX0, BY0, BX1, BY1)} />
    {/* Courtyard only 0.1 mm out: the displays sit 0.3-0.5 mm apart to keep the digit pitch at 12.7 mm. */}
    <courtyardoutline outline={box(BX0 - 0.1, BY0 - 0.1, BX1 + 0.1, BY1 + 0.1).slice(0, 4)} />
  </footprint>
)

// ---------------------------------------------------------------- 5641AS
/**
 * KiCad's Display_7Segment/CC56-12GWA, which fits the XLITX 5641AS (0.56 in four-digit
 * display), with its courtyard brought in to 0.1 mm outside the body. KiCad's courtyard is
 * exactly 50.8 mm long, the displays' pitch, so the courtyards of U3 and U4 touch; KiCad
 * allows that, tscircuit counts it as an overlap. Pins 1-6 down the left row, 7-12 up the
 * right one, seen in KiCad's orientation (the board turns it 90 degrees).
 */
export const CC56Footprint = (
  <footprint>
    {[0, 1, 2, 3, 4, 5].map((i) => (
      <Fragment key={`l${i}`}>
        <platedhole portHints={[String(i + 1)]} pcbX={0} pcbY={-i * 2.54} holeDiameter={1}
          {...(i === 0
            ? { shape: "circular_hole_with_rect_pad", rectPadWidth: 1.5, rectPadHeight: 1.5 }
            : { shape: "circle", outerDiameter: 1.5 })} />
      </Fragment>
    ))}
    {[0, 1, 2, 3, 4, 5].map((i) => (
      <Fragment key={`r${i}`}>
        <platedhole portHints={[String(12 - i)]} pcbX={15.24} pcbY={-i * 2.54} shape="circle"
          holeDiameter={1} outerDiameter={1.5} />
      </Fragment>
    ))}
    <silkscreenpath strokeWidth={0.12} route={box(-2, -31.62, 17.24, 18.92)} />
    {/* Pin 1 mark */}
    <silkscreenpath strokeWidth={0.12} route={[{ x: -2.38, y: -1 }, { x: -2.38, y: 1 }]} />
    {/* Reference under the display's centre, 3.6 mm below its pins, as display_board.py
        puts it; level once the board turns the footprint 90 degrees. */}
    <silkscreentext text="{NAME}" pcbX={-3.6} pcbY={-6.35} pcbRotation={270} fontSize={1} />
    <fabricationnotepath strokeWidth={0.1} route={[
      { x: -1.88, y: 1 }, { x: -1.88, y: 18.8 }, { x: 17.12, y: 18.8 }, { x: 17.12, y: -31.5 },
      { x: -1.88, y: -31.5 }, { x: -1.88, y: -1 }, { x: -0.88, y: 0 }, { x: -1.88, y: 1 },
    ]} />
    <courtyardoutline outline={box(-1.98, -31.6, 17.22, 18.9).slice(0, 4)} />
  </footprint>
)
