/**
 * The footprints KiCad's library lacks, drawn as tools/footprints.py draws them for KiCad,
 * plus KiCad's DO-41 diode footprint, redrawn so its pads are named by polarity.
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
    {/* Outline on three sides; the USB end sits at the main board's edge. */}
    <silkscreenpath strokeWidth={0.12} route={[
      { x: NX0 + 1, y: NY1 + 0.12 }, { x: NX1 + 0.12, y: NY1 + 0.12 },
      { x: NX1 + 0.12, y: NY0 - 0.12 }, { x: NX0 + 1, y: NY0 - 0.12 },
    ]} />
    {/* Female header strips */}
    <silkscreenpath strokeWidth={0.12} route={box(-1.27, -1.27, 14 * 2.54 + 1.27, 1.27)} />
    <silkscreenpath strokeWidth={0.12} route={box(-1.27, ROW - 1.27, 14 * 2.54 + 1.27, ROW + 1.27)} />
    {/* Micro-USB socket, which overhangs the board end by about 1 mm */}
    <silkscreenpath strokeWidth={0.12} route={box(NX0 + 1, ROW / 2 - 4, NX0 + 5, ROW / 2 + 4)} />
    <silkscreentext text="USB" pcbX={NX0 + 3} pcbY={ROW / 2} pcbRotation={90} fontSize={1} />
    {/* Antenna end: no copper under it on the main board */}
    <silkscreentext text="ANTENNA" pcbX={NX1 - 4.5} pcbY={ROW / 2} pcbRotation={90} fontSize={1} />
    <silkscreentext text="{NAME}" pcbX={18} pcbY={19.5} fontSize={1.2} />
    <fabricationnotepath strokeWidth={0.1} route={box(NX0, NY0, NX1, NY1)} />
    <courtyardoutline outline={box(NX0 - 1.5, NY0 - 0.5, NX1 + 0.5, NY1 + 0.5).slice(0, 4)} />
  </footprint>
)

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

// ---------------------------------------------------------------- DO-41
/**
 * KiCad's Diode_THT/D_DO-41_SOD81_P10.16mm_Horizontal. With the kicad: footprint,
 * tscircuit joins KiCad's pad 1, the cathode, to the diode's pin1, which is its anode.
 * Origin at the cathode pad, the anode 10.16 mm to the right.
 */
export const DO41 = (
  <footprint>
    <platedhole portHints={["cathode"]} pcbX={0} pcbY={0} shape="circular_hole_with_rect_pad"
      holeDiameter={1.1} rectPadWidth={2.2} rectPadHeight={2.2} />
    <platedhole portHints={["anode"]} pcbX={10.16} pcbY={0} shape="circle" holeDiameter={1.1} outerDiameter={2.2} />
    <silkscreenpath strokeWidth={0.12} route={box(2.36, -1.47, 7.8, 1.47)} />
    <silkscreenpath strokeWidth={0.12} route={[{ x: 1.34, y: 0 }, { x: 2.36, y: 0 }]} />
    <silkscreenpath strokeWidth={0.12} route={[{ x: 7.8, y: 0 }, { x: 8.82, y: 0 }]} />
    {/* Cathode band */}
    {[3.14, 3.26, 3.38].map((x) => (
      <Fragment key={x}>
        <silkscreenpath strokeWidth={0.12} route={[{ x, y: -1.47 }, { x, y: 1.47 }]} />
      </Fragment>
    ))}
    <silkscreentext text="K" pcbX={0} pcbY={2.1} fontSize={1} />
    <silkscreentext text="{NAME}" pcbX={5.08} pcbY={2.47} fontSize={1} />
    <fabricationnotepath strokeWidth={0.1} route={box(2.48, -1.35, 7.68, 1.35)} />
    <courtyardoutline outline={box(-1.35, -1.6, 11.51, 1.6).slice(0, 4)} />
  </footprint>
)
