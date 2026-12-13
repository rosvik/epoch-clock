/**
 * Display board, 141.4 x 32 mm.
 *
 * The 5261AS (U5) and two 5641AS (U3, U4) in one row on the front, and the two 1-row pin
 * headers for the Dupont cables on the back, below the displays, so their solder joints
 * aren't hidden under a display. Display centres are 38.1 and 50.8 mm apart, so all ten
 * digits sit 12.7 mm apart.
 *
 * Placement is that of the KiCad board this was re-created from (pcb/display, now in
 * Git history), apart from the headers, which have since grown the cables' ground pins.
 * Every part takes its connections from tools/netlist.json (lib/netlist.ts); the headers
 * take theirs from lib/connectors.ts.
 */
import { Fragment } from "react"
import { J2_PINS, J3_PINS, headerConnections, pinLabels } from "./lib/connectors"
import { g, hideRef, placer } from "./lib/layout"
import { wiring } from "./lib/netlist"
import { Display5261, Display5641, FP } from "./lib/parts"
import { SavedRoutes } from "./lib/routes"
import { silkscreen } from "./lib/silkscreen"
import routes from "./routes/display.json"

const W = 141.4
const H = 32
const at = placer(W, H)
const { Text, PinLabels } = silkscreen(at)

const ROW = g(30) // bottom pin row of every display
const C5 = g(31) // centre of U5 (5261AS)
const C3 = C5 + 38.1, C4 = C5 + 88.9 // centres of U3 and U4 (5641AS)
// The headers sit on the back. Seen from the front their pin 1 is at the right end.
const J_Y = g(41)
const J3_X = g(61) // pin 1; the last pin stays clear of the corner hole
const J2_X = (C3 + C4) / 2 + ((J2_PINS.length - 1) / 2) * 2.54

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
    <schematicsection name="j2" displayName="Cable J2: the eight 5641AS digits (U1 on the main board)" />
    <schematicsection name="j3" displayName="Cable J3: the two 5261AS digits (U2 on the main board)" />

    {/* ------------------------------------------------ displays, left to right */}
    <Display5261
      name="U5"
      schSectionName="j3" schX={12.7} schY={-0.2}
      {...at(C5 - 5.08, ROW)}
      connections={wiring("U5")}
    />
    {/* CC1 is each display's leftmost digit. */}
    <Display5641 name="U3" schSectionName="j2" schX={3.4} schY={1.5} {...at(C3 - 6.35, ROW)} pcbRotation={90}
      connections={wiring("U3")} />
    <Display5641 name="U4" schSectionName="j2" schX={3.4} schY={-1.5} {...at(C4 - 6.35, ROW)} pcbRotation={90}
      connections={wiring("U4")} />

    {/* ------------------------------------------------ cables from the main board, on the back */}
    <pinheader name="J3" pinCount={J3_PINS.length} schSectionName="j3" schX={8.3} schY={0} footprint={FP.header(J3_PINS.length)} {...at(J3_X, J_Y)} pcbRotation={270} layer="bottom" pcbSx={hideRef}
      pinLabels={pinLabels(J3_PINS)} connections={headerConnections(J3_PINS)} />
    <pinheader name="J2" pinCount={J2_PINS.length} schSectionName="j2" schX={-0.75} schY={0} footprint={FP.header(J2_PINS.length)} {...at(J2_X, J_Y)} pcbRotation={270} layer="bottom" pcbSx={hideRef}
      pinLabels={pinLabels(J2_PINS)} connections={headerConnections(J2_PINS)} />

    {HOLES.map(([x, y], i) => (
      <Fragment key={i}>
        <hole name={`H${i + 1}`} diameter="3.2mm" {...at(x, y)} />
      </Fragment>
    ))}
    {/* Ground pours on both sides, joined to the main board's ground by the cables' ground
        wires. Nothing on this board draws current from them; they screen the tracks. */}
    <copperpour connectsTo="net.GND" layer="top" boardEdgeMargin="0.5mm" />
    <copperpour connectsTo="net.GND" layer="bottom" boardEdgeMargin="0.5mm" />

    {/* ------------------------------------------------ silkscreen */}
    <Text text="EPOCH CLOCK display board v1" x={W / 2 - 2} y={H - 1.6} />
    {/* Back: every cable pin named, as on the main board, with the cable's name below. */}
    <PinLabels x1={J3_X} y={J_Y - 1.5} nets={J3_PINS} step={-2.54} layer="bottom" />
    <PinLabels x1={J2_X} y={J_Y - 1.5} nets={J2_PINS} step={-2.54} layer="bottom" />
    <Text text="J3: cable from main J3" x={J3_X - (J3_PINS.length - 1) * 1.27} y={J_Y + 2.7} layer="bottom" />
    <Text text="J2: cable from main J2" x={J2_X - (J2_PINS.length - 1) * 1.27} y={J_Y + 2.7} layer="bottom" />
    <Text text="JLCJLCJLCJLC" x={49} y={J_Y} layer="bottom" />
    <Text text="EPOCH CLOCK display board v1" x={40} y={ROW - 7.6} size={1.2} layer="bottom" />
    <Text text="displays on the other side" x={40} y={ROW - 5.6} layer="bottom" />
  </board>
)
