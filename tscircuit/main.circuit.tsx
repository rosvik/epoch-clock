/**
 * Main board, 60 x 49.5 mm.
 *
 * NodeMCU on female headers, a 74AHCT125 with pull resistors on its inputs and series
 * resistors on its outputs, a 1-row pin header (J2) for the Dupont cable to the display
 * board, which carries the MAX7219s, a second 5 V input (J4) joined to the USB supply
 * through Schottky diodes D1 and D2 with a bulk capacitor (C6), a header (J5) for the
 * brightness pot, which mounts off the board, and a female header (J6) for an optional GPS
 * module, which hangs off the right edge.
 *
 * Every part takes its connections from tools/netlist.json (lib/netlist.ts), where +5V is
 * called V5 here and 3V3 V3_3; J2 takes its from lib/connectors.ts.
 */
import { Fragment } from "react"
import { J2_PINS, headerConnections, pinLabels } from "./lib/connectors"
import { g, hideRef, placer, refAt } from "./lib/layout"
import { openPins, wiring } from "./lib/netlist"
import { AHCT125, FP, MAX7219, NodeMCU } from "./lib/parts"
import { SavedRoutes } from "./lib/routes"
import { silkscreen } from "./lib/silkscreen"
import routes from "./routes/main.json"

const W = 60
const H = 49.5 // the bottom edge sits where the ESP-12E's antenna begins
const at = placer(W, H)

// ---------------------------------------------------------------- placement
// The NodeMCU stands at the left edge with its USB socket at the top edge, which faces the
// back panel. Turned 270 degrees, its pads 1-15 run down the left column from the USB end
// and 16-30 down the right one. Its antenna end overhangs the bottom edge, so no copper
// lies under the antenna. R3-R8 lie under the NodeMCU, between its header strips; the
// rest stands in a strip to its right.
const J1_X = g(5), J1_Y = g(17) // pad 1, the USB end of the left column
const R_X1 = g(19), R_X2 = R_X1 + 10.16 // R3-R8's pads, under the NodeMCU
const R_Y = (k: number) => g(37 + 5 * k) // rows 3.175 mm apart, R4 level with D7
const X0 = g(57) // left edge of the strip right of the NodeMCU: U6, D1, D2, C5, C6, J2
const U6_Y = g(17) // pin 1 of the 74AHCT125 (bottom row; notch left)
const D1_Y = g(31), D2_Y = g(37)
const C6_X = g(61), C6_Y = g(49) // + pad; the body's centre is 1.75 mm to the right
const J_Y = g(74) // the cable header J2; its pins run right from X0
const RIGHT = g(91) // column of J6, J4 and J5 at the right edge
const J6_Y = g(28) // pin 1 (VCC), at the bottom: the pins run up
const J4_Y = g(48), J5_Y = g(58)

// The GY-GPS6MV2 (26.3 x 35.3 mm, measured; pins assumed centred on a short edge, 2 mm in)
// plugs into J6 and lies to its right, off the board, its pins 2 mm in from its left edge.
const GPS_W = 35.3, GPS_H = 26.3, GPS_EDGE = 2.0
const GPS_X1 = RIGHT - GPS_EDGE, GPS_YC = J6_Y - 1.5 * 2.54

// Three holes: two at the right corners, one between the header strips under the
// NodeMCU's USB end (fit its screw before plugging the NodeMCU in).
const HOLES = [[J1_X + 13.97, 7.6], [W - 4, 4], [W - 4.5, H - 3.5]]

const { Text, PinLabels, Diode } = silkscreen(at)
const Vertical = (p: { text: string; x: number; y: number }) => (
  <silkscreentext text={p.text} {...at(p.x, p.y)} pcbRotation={90} fontSize={1} />
)

export default ({ reroute = false }: { reroute?: boolean }) => (
  <board
    width={W}
    height={H}
    title="Epoch Clock main board"
    defaultTraceWidth="0.3mm"
    // 0.3 mm tracks and 0.6 mm vias with a 0.3 mm drill, and KiCad's default clearances
    minTraceWidth="0.3mm"
    minViaHoleDiameter="0.3mm"
    minViaPadDiameter="0.6mm"
    minTraceToPadEdgeClearance="0.2mm"
    minViaEdgeToPadEdgeClearance="0.2mm"
    // 0.2 mm of copper between 0.6 mm vias
    minViaHoleEdgeToViaHoleEdgeClearance="0.5mm"
    enableViaStitching
    viaStitchPitch="12mm"
    minBoardEdgeClearance="0.5mm"
    // KiCad's library footprints carry their own name and REF** as fab-layer text; in
    // KiCad those fields hold the part's value, here they only clutter the previews.
    pcbSx={{ "& fabricationnotetext": { visibility: "hidden" } }}
  >
    <SavedRoutes paths={routes} reroute={reroute} />

    <net name="V5" isPowerNet nominalTraceWidth="0.5mm" />
    <net name="USB_5V" isPowerNet nominalTraceWidth="0.5mm" />
    <net name="EXT_5V" isPowerNet nominalTraceWidth="0.5mm" />
    <net name="V3_3" isPowerNet />
    <net name="GND" isGroundNet nominalTraceWidth="0.5mm" />

    {/* Schematic sections; each part below names its section and place (schX, schY). */}
    <schematicsection name="mcu" displayName="NodeMCU, 3.3 V to 5 V buffer, boot-time pulls" />
    <schematicsection name="cable" displayName="Cable to the display board" />
    <schematicsection name="power" displayName="5 V supply and decoupling" />
    <schematicsection name="offboard" displayName="Off-board: brightness pot and GPS" />

    {/* ------------------------------------------------ NodeMCU and level shifter */}
    <NodeMCU
      name="J1"
      schSectionName="mcu" schX={-11} schY={0} schWidth={1.72}
      {...at(J1_X, J1_Y)}
      pcbRotation={270}
      connections={wiring("J1")}
      noConnect={openPins("J1", 30)}
    />
    <AHCT125
      name="U6"
      schSectionName="mcu" schX={-4} schY={0.3}
      {...at(X0, U6_Y)}
      pcbRotation={90}
      pcbSx={refAt(at, { x: X0, y: U6_Y, rot: 90 }, X0 + 7.62, U6_Y - 3.81, 1.2)}
      // The unused fourth buffer has its input and enable tied high and its output open.
      connections={wiring("U6")}
      noConnect={openPins("U6", 14)}
    />
    <capacitor name="C5" capacitance="100nF" footprint={FP.C_DISC} schSectionName="power" schX={-4.8} schY={5.5} schRotation={270} {...at(X0, U6_Y + g(6))}
      connections={wiring("C5")}
      pcbSx={refAt(at, { x: X0, y: U6_Y + g(6) }, X0 - 2.3, U6_Y + g(6))} />
    {/* Pull resistors on U6's inputs, lying under the NodeMCU level with the pins they
        pull: R4 (DIN) and R3 (CLK) to GND, R5 (LOAD) to 3.3 V, so the MAX7219s see no
        clock or latch edges while the ESP8266 boots. Pad 1 on the left. */}
    <resistor name="R4" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-7} schY={-3} schRotation={270} {...at(R_X1, R_Y(0))}
      pcbSx={refAt(at, { x: R_X1, y: R_Y(0) }, R_X1 + 5.08, R_Y(0))} connections={wiring("R4")} />
    <resistor name="R5" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-6} schY={-3} schRotation={90} {...at(R_X1, R_Y(1))}
      pcbSx={refAt(at, { x: R_X1, y: R_Y(1) }, R_X1 + 5.08, R_Y(1))} connections={wiring("R5")} />
    <resistor name="R3" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-8} schY={-3} schRotation={270} {...at(R_X1, R_Y(2))}
      pcbSx={refAt(at, { x: R_X1, y: R_Y(2) }, R_X1 + 5.08, R_Y(2))} connections={wiring("R3")} />

    {/* ------------------------------------------------ cable to the display board */}
    {/* Series resistors on U6's outputs, under the NodeMCU below the pulls. With the
        cable's capacitance they slow U6's edges to a few ns, so the clock line doesn't ring
        and clock twice, and limit the current if a plug goes on one pin off. Pad 1 (U6's
        side) on the right. */}
    {(["R6", "R7", "R8"] as const).map((name, i) => (
      <Fragment key={name}>
        <resistor name={name} resistance="330" footprint={FP.R_AXIAL} schSectionName="cable" schX={0} schY={[0, 1, -1][i]} schRotation={0}
          {...at(R_X2, R_Y(3 + i))} pcbRotation={180}
          pcbSx={refAt(at, { x: R_X2, y: R_Y(3 + i), rot: 180 }, R_X1 + 5.08, R_Y(3 + i))} connections={wiring(name)} />
      </Fragment>
    ))}
    <pinheader name="J2" pinCount={J2_PINS.length} schSectionName="cable" schX={2} schY={0} schFacingDirection="left" schPinSpacing={0.5} schWidth={0.675} footprint={FP.header(J2_PINS.length)} {...at(X0, J_Y)} pcbRotation={90} pcbSx={hideRef}
      pinLabels={pinLabels(J2_PINS)} connections={headerConnections(J2_PINS)} />

    {/* ------------------------------------------------ power */}
    {/* Second 5 V input at the right edge. D1 (J4 -> rail) and D2 (USB VU -> rail). */}
    <pinheader name="J4" pinCount={2} schSectionName="power" schX={-13} schY={5.5} footprint={FP.header(2)} {...at(RIGHT, J4_Y)}
      pcbSx={hideRef} pinLabels={["EXT_5V", "GND"]}
      connections={wiring("J4")} />
    <diode name="D1" manufacturerPartNumber="1N5817" schSectionName="power" schX={-11} schY={6} footprint={FP.DO41}
      {...at(X0 + 5.08, D1_Y)} pcbRotation={180} connections={wiring("D1")} />
    <Diode name="D1" x={X0} y={D1_Y} dir={1} />
    <diode name="D2" manufacturerPartNumber="1N5817" schSectionName="power" schX={-11} schY={5} footprint={FP.DO41}
      {...at(X0 + 5.08, D2_Y)} connections={wiring("D2")} />
    <Diode name="D2" x={X0 + 10.16} y={D2_Y} dir={-1} />
    {/* Bulk capacitor on the 5 V rail: it supplies the MAX7219s' current steps, so the USB
        cable and the NodeMCU's regulator see a steadier load. */}
    <capacitor name="C6" capacitance="470uF" polarized footprint={FP.CP_8MM} schSectionName="power" schX={-6} schY={5.5} schRotation={270} {...at(C6_X, C6_Y)}
      pcbSx={refAt(at, { x: C6_X, y: C6_Y }, C6_X + 1.75, C6_Y + 5.3)}
      connections={wiring("C6")} />

    {/* ------------------------------------------------ off-board parts */}
    {/* Brightness pot: pins 1-3 go to pot pins 1-3 (GND, wiper, 3.3 V). */}
    <pinheader name="J5" pinCount={3} schSectionName="offboard" schX={3} schY={5.5} footprint={FP.header(3)} {...at(RIGHT, J5_Y)}
      pcbSx={hideRef} pinLabels={["GND", "POT", "V3_3"]}
      connections={wiring("J5")} />
    {/* GPS module socket, pin 1 at the bottom. The GY-GPS6MV2's own pins plug in, top to
        bottom GND, TX, RX, VCC, with the module lying to the right, off the board. */}
    <pinheader name="J6" pinCount={4} schSectionName="offboard" schX={5.5} schY={5.5} gender="female" footprint={FP.SOCKET_1X04} {...at(RIGHT, J6_Y)}
      pcbRotation={180} pcbSx={hideRef}
      pinLabels={["VCC", "RX", "TX", "GND"]}
      connections={wiring("J6")} />

    {/* ------------------------------------------------ mechanical */}
    {HOLES.map(([x, y], i) => (
      <Fragment key={i}>
        <hole name={`H${i + 1}`} diameter="3.2mm" {...at(x, y)} />
      </Fragment>
    ))}
    <copperpour connectsTo="net.GND" layer="top" boardEdgeMargin="0.5mm" />
    <copperpour connectsTo="net.GND" layer="bottom" boardEdgeMargin="0.5mm" />

    {/* ------------------------------------------------ silkscreen */}
    {/* Every header pin named; the headers' names stand beside them. */}
    {["GND", "TX", "RX", "VCC"].map((t, k) => <Fragment key={t}><Text text={t} x={RIGHT - 3.3} y={J6_Y - (3 - k) * 2.54} /></Fragment>)}
    <Text text="J6 GPS" x={RIGHT - 1} y={J6_Y + 2.4} />
    {["GND", "POT", "3V3"].map((t, k) => <Fragment key={t}><Text text={t} x={RIGHT - 3.3} y={J5_Y + k * 2.54} /></Fragment>)}
    <Vertical text="J5 POT" x={RIGHT - 6.3} y={J5_Y + 2.54} />
    <Text text="+5V" x={RIGHT - 3.3} y={J4_Y} />
    <Text text="GND" x={RIGHT - 3.3} y={J4_Y + 2.54} />
    <Vertical text="J4 5V ONLY" x={RIGHT - 6.3} y={J4_Y + 1.27} />
    <PinLabels x1={X0} y={J_Y - 1.5} nets={J2_PINS} />
    <Text text="J2: to display" x={X0 + 7.62} y={J_Y - 7} />
    <Text text="EPOCH CLOCK" x={J1_X + 13.97} y={42.5} size={1.5} layer="bottom" />
    <Text text="main board v1" x={J1_X + 13.97} y={44.7} layer="bottom" />
    <Text text="5 V: NodeMCU USB or J4" x={J1_X + 13.97} y={46.5} layer="bottom" />
    <Text text="JLCJLCJLCJLC" x={J1_X + 13.97} y={12} layer="bottom" />
    {/* Where the GPS module lies, as a note: it isn't in the Gerbers. */}
    <pcbnoterect {...at(GPS_X1 + GPS_W / 2, GPS_YC)} width={GPS_W} height={GPS_H} strokeWidth={0.12} isStrokeDashed />
    <pcbnotetext text="GPS module (U7), 11 mm up" {...at(GPS_X1 + GPS_W / 2, GPS_YC)} />
  </board>
)

