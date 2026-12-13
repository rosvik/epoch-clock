/**
 * Display board, 141.4 x 44.7 mm.
 *
 * The 5261AS (U5) and two 5641AS (U3, U4) in one row on the front. On the back, the two
 * MAX7219s (U1, U2) with their resistors and capacitors in a strip above the displays,
 * and the 1-row pin header for the Dupont cable below them, beside the bulk capacitor
 * C7. Nothing on the back sits behind a display, where its leads would come through
 * under the display's body. Display centres are 38.1 and 50.8 mm apart, so all ten
 * digits sit 12.7 mm apart.
 *
 * The displays are placed as on the KiCad board this was re-created from (pcb/display,
 * now in Git history), 12.7 mm lower, to make room for the strip. Every part takes its
 * connections from tools/netlist.json (lib/netlist.ts); the header takes its from
 * lib/connectors.ts.
 */
import { Fragment } from "react"
import { J2_PINS, headerConnections, pinLabels } from "./lib/connectors"
import { g, hideRef, placer, refAt } from "./lib/layout"
import { openPins, wiring } from "./lib/netlist"
import { Display5261, Display5641, FP, MAX7219 } from "./lib/parts"
import { SavedRoutes } from "./lib/routes"
import { silkscreen } from "./lib/silkscreen"
import routes from "./routes/display.json"

const W = 141.4
const H = 44.7
const at = placer(W, H)
const { Text, PinLabels } = silkscreen(at)

const DY = g(20) // the strip above the displays
const ROW = DY + g(30) // bottom pin row of every display
const C5 = g(31) // centre of U5 (5261AS)
const C3 = C5 + 38.1, C4 = C5 + 88.9 // centres of U3 and U4 (5641AS)

// The MAX7219s, on the back above the displays: pin rows at y = g(7) and g(19), clear of
// the displays' bodies (top edge 14.6 mm) and of their pins' solder joints on the back.
const CHIP_Y1 = g(7), CHIP_Y2 = g(19), CHIP_MID = (CHIP_Y1 + CHIP_Y2) / 2
const RC_Y = g(4), CAP_Y = g(14) // rows of the resistors and of the capacitors beside them
const U2_X = g(21) // its left pin column, above U5, clear of the corner hole by a track's width
const U1_X = g(109) // above where U3 and U4 meet

// The cable header sits on the back below the displays. Seen from the front its pin 1 is
// at the right end.
const J_Y = DY + g(41)
const J2_X = W / 2 + ((J2_PINS.length - 1) / 2) * 2.54
const C7_X = J2_X + g(16)

const HOLES = [[3.5, 3.5], [W - 3.5, 3.5], [3.5, H - 3.5], [W - 3.5, H - 3.5]]

export default ({ reroute = false }: { reroute?: boolean }) => (
  <board
    width={W}
    height={H}
    title="Epoch Clock display board"
    defaultTraceWidth="0.3mm"
    // 0.3 mm tracks and 0.6 mm vias with a 0.3 mm drill, and KiCad's default clearances
    minTraceWidth="0.3mm"
    minViaHoleDiameter="0.3mm"
    minViaPadDiameter="0.6mm"
    minTraceToPadEdgeClearance="0.2mm"
    minViaEdgeToPadEdgeClearance="0.2mm"
    // 0.2 mm of copper between 0.6 mm vias
    minViaHoleEdgeToViaHoleEdgeClearance="0.5mm"
    minBoardEdgeClearance="0.5mm"
    // Join the two ground pours wherever there is room
    enableViaStitching
    viaStitchPitch="12mm"
    // KiCad's library footprints carry their own name and REF** as fab-layer text; in
    // KiCad those fields hold the part's value, here they only clutter the previews.
    pcbSx={{ "& fabricationnotetext": { visibility: "hidden" } }}
  >
    <SavedRoutes paths={routes} reroute={reroute} />

    {/* Schematic sections; each part below names its section and place (schX, schY). */}
    <schematicsection name="u1" displayName="MAX7219 U1 (device 0) and the eight 5641AS digits" />
    <schematicsection name="u2" displayName="MAX7219 U2 (device 1) and the two 5261AS digits" />
    <schematicsection name="cable" displayName="Cable from the main board, and the 5 V decoupling" />

    {/* ------------------------------------------------ displays, left to right */}
    <Display5261
      name="U5"
      schSectionName="u2" schX={20} schY={0}
      {...at(C5 - 5.08, ROW)}
      connections={wiring("U5")}
    />
    {/* CC1 is each display's leftmost digit. */}
    <Display5641 name="U3" schSectionName="u1" schX={3} schY={1.5} {...at(C3 - 6.35, ROW)} pcbRotation={90}
      connections={wiring("U3")} />
    <Display5641 name="U4" schSectionName="u1" schX={3} schY={-1.5} {...at(C4 - 6.35, ROW)} pcbRotation={90}
      connections={wiring("U4")} />

    {/* ------------------------------------------------ MAX7219s and their parts, on the back */}
    {/* Each sits in a socket. Seen from the front its pins run clockwise, so seen from the
        back, where the chip goes in, they run anticlockwise from the notch as on any DIP:
        U1's pin 1 is at the left end of its upper row, U2's (turned round, which routes
        better) at the right end of its lower row. Each one's resistor lies along the top
        edge and its capacitors sit between it and the next chip. */}
    <MAX7219
      name="U1"
      schSectionName="u1" schX={-3} schY={0}
      {...at(U1_X, CHIP_Y1)}
      layer="bottom"
      pcbRotation={90}
      pcbSx={refAt(at, { x: U1_X, y: CHIP_Y1, rot: 90, bottom: true }, U1_X + 13.97, CHIP_MID, 1.2)}
      connections={wiring("U1")}
    />
    <resistor name="R1" resistance="18k" footprint={FP.R_AXIAL} schSectionName="u1" schX={-7} schY={1.5} schRotation={90} {...at(U1_X + g(52), RC_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("R1")} />
    <capacitor name="C1" capacitance="10uF" polarized footprint={FP.CP_5MM} schSectionName="cable" schX={-13.8} schY={-2.5} schRotation={270} {...at(U1_X + g(55), CAP_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("C1")} />
    <capacitor name="C2" capacitance="100nF" footprint={FP.C_DISC} schSectionName="cable" schX={-12.6} schY={-2.5} schRotation={270} {...at(U1_X + g(64), CAP_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("C2")} />

    {/* U2 drives only the two-digit 5261AS, so DIG2-DIG7 and its DOUT stay open. */}
    <MAX7219
      name="U2"
      schSectionName="u2" schX={15} schY={0}
      {...at(U2_X + 27.94, CHIP_Y2)}
      layer="bottom"
      pcbRotation={270}
      pcbSx={refAt(at, { x: U2_X + 27.94, y: CHIP_Y2, rot: 270, bottom: true }, U2_X + 13.97, CHIP_MID, 1.2)}
      connections={wiring("U2")}
      noConnect={openPins("U2", 24)}
    />
    <resistor name="R2" resistance="18k" footprint={FP.R_AXIAL} schSectionName="u2" schX={11} schY={1.5} schRotation={90} {...at(U2_X + g(52), RC_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("R2")} />
    <capacitor name="C3" capacitance="10uF" polarized footprint={FP.CP_5MM} schSectionName="cable" schX={-11.4} schY={-2.5} schRotation={270} {...at(U2_X + g(55), CAP_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("C3")} />
    <capacitor name="C4" capacitance="100nF" footprint={FP.C_DISC} schSectionName="cable" schX={-10.2} schY={-2.5} schRotation={270} {...at(U2_X + g(64), CAP_Y)} layer="bottom" pcbRotation={180}
      connections={wiring("C4")} />

    {/* ------------------------------------------------ cable from the main board, on the back */}
    <pinheader name="J2" pinCount={J2_PINS.length} schSectionName="cable" schX={-13} schY={0} footprint={FP.header(J2_PINS.length)} {...at(J2_X, J_Y)} pcbRotation={270} layer="bottom" pcbSx={hideRef}
      pinLabels={pinLabels(J2_PINS)} connections={headerConnections(J2_PINS)} />
    {/* Bulk capacitor where the supply comes in: it covers the MAX7219s' current steps as
        they scan, so the cable's 5 V and ground wires carry a steadier current. */}
    <capacitor name="C7" capacitance="220uF" polarized footprint={FP.CP_6MM} schSectionName="cable" schX={-15} schY={-2.5} schRotation={270} {...at(C7_X, J_Y)} layer="bottom"
      connections={wiring("C7")} />

    {HOLES.map(([x, y], i) => (
      <Fragment key={i}>
        <hole name={`H${i + 1}`} diameter="3.2mm" {...at(x, y)} />
      </Fragment>
    ))}
    {/* Ground pours on both sides, which return the MAX7219s' current to the cable's ground
        wires and screen the tracks. */}
    <copperpour connectsTo="net.GND" layer="top" boardEdgeMargin="0.5mm" />
    <copperpour connectsTo="net.GND" layer="bottom" boardEdgeMargin="0.5mm" />

    {/* ------------------------------------------------ silkscreen */}
    <Text text="EPOCH CLOCK display board v1" x={W / 2 - 2} y={H - 1.6} />
    {/* Back: every cable pin named, as on the main board, with the cable's name below. */}
    <PinLabels x1={J2_X} y={J_Y - 1.5} nets={J2_PINS} step={-2.54} layer="bottom" />
    <Text text="J2: cable from main J2" x={J2_X - (J2_PINS.length - 1) * 1.27} y={J_Y + 2.7} layer="bottom" />
    <Text text="JLCJLCJLCJLC" x={49} y={J_Y} layer="bottom" />
    <Text text="EPOCH CLOCK display board v1" x={40} y={ROW - 7.6} size={1.2} layer="bottom" />
    <Text text="displays on the other side" x={40} y={ROW - 5.6} layer="bottom" />
  </board>
)
