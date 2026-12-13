/**
 * Main board, 99.9 x 79.9 mm.
 *
 * NodeMCU on female headers, a 74AHCT125 with pull resistors on its inputs, both MAX7219s
 * with their resistors and capacitors, two 1-row pin headers (J2, J3) for Dupont cables to
 * the display board, a second 5 V input (J4) joined to the USB supply through Schottky
 * diodes D1 and D2 with a bulk capacitor (C6), a header (J5) for the brightness pot, which
 * mounts off the board, and a female header (J6) for an optional GPS module.
 *
 * Placement is that of the KiCad board this was re-created from (pcb/main, now in Git
 * history), apart from J2 and J3, which spread out when the cables gained ground wires.
 * Every part takes its connections from tools/netlist.json (lib/netlist.ts), where +5V
 * is called V5 here and 3V3 V3_3; the cable headers take theirs from lib/connectors.ts.
 */
import { Fragment } from "react"
import { J2_PINS, J3_PINS, headerConnections, pinLabels } from "./lib/connectors"
import { g, hideRef, placer, refAt } from "./lib/layout"
import { openPins, wiring } from "./lib/netlist"
import { AHCT125, FP, MAX7219, NodeMCU } from "./lib/parts"
import { SavedRoutes } from "./lib/routes"
import { silkscreen } from "./lib/silkscreen"
import routes from "./routes/main.json"

const W = 99.9 // 0.1 mm under 100 x 80 so JLCPCB's size check stays inside 100 x 100
const H = 79.9
const at = placer(W, H)

// ---------------------------------------------------------------- placement
// The NodeMCU stands at the left edge with its USB socket at the top edge, away from the
// display cables at the bottom. Turned 270 degrees, its pads 1-15 run down the left column
// from the USB end and 16-30 down the right one; the antenna end points at J2.
const J1_X = g(5), J1_Y = g(17) // pad 1, the USB end of the left column
const U6_X = g(64), U6_Y = g(38) // pin 1 of the 74AHCT125 (bottom row; notch left)
const U1_X = g(57), U1_Y = g(101) // pin 1 of each MAX7219 (bottom row; notch left)
const U2_X = g(89), U2_Y = g(72)
const J_Y = g(117) // pin row of J2 and J3
const J2_X = g(13), J3_X = g(97) // pin 1 of each; the pins run right
const RIGHT = g(153) // column of J4, J5 and J6 at the right edge
const J4_Y = g(36), J5_Y = g(53), J6_Y = g(83)
const C6_X = g(96), C6_Y = g(35) // + pad; the body's centre is 1.75 mm to the right

// Each MAX7219's resistor and capacitors sit in a row above it, by its V+ and ISET pins
// (19, 18). U2's row is one grid step lower, clear of D2's cathode mark.
const U1_ROW = U1_Y - g(22)
const U2_ROW = U2_Y - g(21)

// The GY-GPS6MV2 (26.3 x 35.3 mm, measured; pins assumed centred on a short edge, 2 mm in)
// plugs into J6 and lies over the board to its left.
const GPS_W = 35.3, GPS_H = 26.3, GPS_EDGE = 2.0
const GPS_X1 = RIGHT + GPS_EDGE, GPS_YC = J6_Y + 1.5 * 2.54

// Under the ESP-12E module's antenna end, between the header rows: no copper.
const ANTENNA = { x1: J1_X + 1.8, y1: J1_Y + 38.7, x2: J1_X + 26.1, y2: J1_Y + 48.4 }

const HOLES = [[37.5, 4], [W - 4, 4], [4, H - 4], [W - 4, H - 4]] // top-left is under the USB end

const { Text, PinLabels, Diode } = silkscreen(at)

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
    <schematicsection name="u1" displayName="MAX7219 for the eight 5641AS digits" />
    <schematicsection name="u2" displayName="MAX7219 for the two 5261AS digits" />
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
      {...at(U6_X, U6_Y)}
      pcbRotation={90}
      pcbSx={refAt(at, { x: U6_X, y: U6_Y, rot: 90 }, U6_X + 7.62, U6_Y - 3.81, 1.2)}
      // The unused fourth buffer has its input and enable tied high and its output open.
      connections={wiring("U6")}
      noConnect={openPins("U6", 14)}
    />
    <capacitor name="C5" capacitance="100nF" footprint={FP.C_DISC} schSectionName="power" schX={-4.8} schY={5.5} schRotation={270} {...at(U6_X - g(6), U6_Y - 7.62)}
      pcbRotation={270} connections={wiring("C5")}
      pcbSx={refAt(at, { x: U6_X - g(6), y: U6_Y - 7.62, rot: 270 }, U6_X - g(6) - 2.4, U6_Y - 7.62 + 2.5)} />
    {/* Pull resistors on U6's inputs, standing below it: R3 (CLK) and R4 (DIN) to GND, R5
        (LOAD) to 3.3 V, so the MAX7219s see no clock or latch edges while the ESP8266
        boots. Pad 1 on top. */}
    <resistor name="R3" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-8} schY={-3} schRotation={270} {...at(U6_X, U6_Y + g(8))} pcbRotation={270}
      connections={wiring("R3")} />
    <resistor name="R4" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-7} schY={-3} schRotation={270} {...at(U6_X + 5.08, U6_Y + g(8))} pcbRotation={270}
      connections={wiring("R4")} />
    <resistor name="R5" resistance="10k" footprint={FP.R_AXIAL} schSectionName="mcu" schX={-6} schY={-3} schRotation={90} {...at(U6_X + 10.16, U6_Y + g(8))} pcbRotation={270}
      connections={wiring("R5")} />

    {/* ------------------------------------------------ MAX7219s */}
    <MAX7219
      name="U1"
      schSectionName="u1" schX={3} schY={0}
      {...at(U1_X, U1_Y)}
      pcbRotation={90}
      pcbSx={refAt(at, { x: U1_X, y: U1_Y, rot: 90 }, U1_X + 13.97, U1_Y - 3.81, 1.2)}
      connections={wiring("U1")}
    />
    <capacitor name="C1" capacitance="10uF" polarized footprint={FP.CP_5MM} schSectionName="power" schX={-3.6} schY={5.5} schRotation={270} {...at(U1_X + g(1), U1_ROW)}
      connections={wiring("C1")} />
    <capacitor name="C2" capacitance="100nF" footprint={FP.C_DISC} schSectionName="power" schX={-2.4} schY={5.5} schRotation={270} {...at(U1_X + 12.7, U1_ROW)} pcbRotation={180}
      connections={wiring("C2")} />
    <resistor name="R1" resistance="18k" footprint={FP.R_AXIAL} schSectionName="u1" schX={0.5} schY={0.8} schRotation={270} {...at(U1_X + 25.4, U1_ROW)} pcbRotation={180}
      connections={wiring("R1")} />

    {/* U2 drives only the two-digit 5261AS, so DIG2-DIG7 and its DOUT stay open. */}
    <MAX7219
      name="U2"
      schSectionName="u2" schX={13} schY={0}
      {...at(U2_X, U2_Y)}
      pcbRotation={90}
      pcbSx={refAt(at, { x: U2_X, y: U2_Y, rot: 90 }, U2_X + 13.97, U2_Y - 3.81, 1.2)}
      connections={wiring("U2")}
      noConnect={openPins("U2", 24)}
    />
    <capacitor name="C3" capacitance="10uF" polarized footprint={FP.CP_5MM} schSectionName="power" schX={-1.2} schY={5.5} schRotation={270} {...at(U2_X + g(1), U2_ROW)}
      connections={wiring("C3")} />
    <capacitor name="C4" capacitance="100nF" footprint={FP.C_DISC} schSectionName="power" schX={0} schY={5.5} schRotation={270} {...at(U2_X + 12.7, U2_ROW)} pcbRotation={180}
      connections={wiring("C4")} />
    <resistor name="R2" resistance="18k" footprint={FP.R_AXIAL} schSectionName="u2" schX={10.5} schY={0.8} schRotation={270} {...at(U2_X + 25.4, U2_ROW)} pcbRotation={180}
      connections={wiring("R2")} />

    {/* ------------------------------------------------ cables to the display board */}
    <pinheader name="J2" pinCount={J2_PINS.length} schSectionName="u1" schX={6} schY={-0.5} footprint={FP.header(J2_PINS.length)} {...at(J2_X, J_Y)} pcbRotation={90} pcbSx={hideRef}
      pinLabels={pinLabels(J2_PINS)} connections={headerConnections(J2_PINS)} />
    <pinheader name="J3" pinCount={J3_PINS.length} schSectionName="u2" schX={16} schY={-0.5} footprint={FP.header(J3_PINS.length)} {...at(J3_X, J_Y)} pcbRotation={90} pcbSx={hideRef}
      pinLabels={pinLabels(J3_PINS)} connections={headerConnections(J3_PINS)} />

    {/* ------------------------------------------------ power */}
    {/* Second 5 V input at the right edge. D1 (J4 -> rail) and D2 (USB VU -> rail). */}
    <pinheader name="J4" pinCount={2} schSectionName="power" schX={-13} schY={5.5} footprint={FP.header(2)} {...at(RIGHT, J4_Y)}
      pcbSx={refAt(at, { x: RIGHT, y: J4_Y }, RIGHT, J4_Y - 2.4)} pinLabels={["EXT_5V", "GND"]}
      connections={wiring("J4")} />
    <diode name="D1" manufacturerPartNumber="1N5817" schSectionName="power" schX={-11} schY={6} footprint={FP.DO41}
      {...at(g(126) + 5.08, g(36))} pcbRotation={180} connections={wiring("D1")} />
    <Diode name="D1" x={g(126)} y={g(36)} dir={1} />
    <diode name="D2" manufacturerPartNumber="1N5817" schSectionName="power" schX={-11} schY={5} footprint={FP.DO41}
      {...at(g(126) - 5.08, g(44))} connections={wiring("D2")} />
    <Diode name="D2" x={g(126)} y={g(44)} dir={-1} />
    {/* Bulk capacitor on the 5 V rail, between U6 and the diodes: it supplies the MAX7219s'
        current steps, so the USB cable and the NodeMCU's regulator see a steadier load. */}
    <capacitor name="C6" capacitance="470uF" polarized footprint={FP.CP_8MM} schSectionName="power" schX={-6} schY={5.5} schRotation={270} {...at(C6_X, C6_Y)}
      pcbSx={refAt(at, { x: C6_X, y: C6_Y }, C6_X + 1.75, C6_Y + 5.3)}
      connections={wiring("C6")} />

    {/* ------------------------------------------------ off-board parts */}
    {/* Brightness pot: pins 1-3 go to pot pins 1-3 (GND, wiper, 3.3 V). */}
    <pinheader name="J5" pinCount={3} schSectionName="offboard" schX={3} schY={5.5} footprint={FP.header(3)} {...at(RIGHT, J5_Y)}
      pcbSx={refAt(at, { x: RIGHT, y: J5_Y }, RIGHT, J5_Y - 2.4)} pinLabels={["GND", "POT", "V3_3"]}
      connections={wiring("J5")} />
    {/* GPS module socket. The GY-GPS6MV2's own pins plug in, top to bottom VCC, RX, TX, GND. */}
    <pinheader name="J6" pinCount={4} schSectionName="offboard" schX={5.5} schY={5.5} gender="female" footprint={FP.SOCKET_1X04} {...at(RIGHT, J6_Y)}
      pcbSx={refAt(at, { x: RIGHT, y: J6_Y }, RIGHT, J6_Y - 2.4)}
      pinLabels={["VCC", "RX", "TX", "GND"]}
      connections={wiring("J6")} />

    {/* ------------------------------------------------ mechanical */}
    {HOLES.map(([x, y], i) => (
      <Fragment key={i}>
        <hole name={`H${i + 1}`} diameter="3.2mm" {...at(x, y)} />
      </Fragment>
    ))}
    <keepout shape="rect" layers={["top", "bottom"]} excludeRefs={[".J1"]}
      {...at((ANTENNA.x1 + ANTENNA.x2) / 2, (ANTENNA.y1 + ANTENNA.y2) / 2)}
      width={ANTENNA.x2 - ANTENNA.x1} height={ANTENNA.y2 - ANTENNA.y1} />
    <copperpour connectsTo="net.GND" layer="top" boardEdgeMargin="0.5mm" />
    <copperpour connectsTo="net.GND" layer="bottom" boardEdgeMargin="0.5mm" />

    {/* ------------------------------------------------ silkscreen */}
    <Text text="EPOCH CLOCK" x={78} y={9} size={2} />
    <Text text="main board v1" x={78} y={12.5} size={1.2} />
    <Text text="NodeMCU + 74AHCT125 + 2x MAX7219" x={78} y={15.5} />
    <Text text="5 V: NodeMCU USB or J4" x={78} y={18} />
    <Text text="+5V" x={RIGHT - 3.3} y={J4_Y} />
    <Text text="GND" x={RIGHT - 3.3} y={J4_Y + 2.54} />
    <Text text="5V ONLY" x={RIGHT - 1.4} y={J4_Y + 2.54 + 2.6} />
    {["GND", "POT", "3V3"].map((t, k) => <Fragment key={t}><Text text={t} x={RIGHT - 3.3} y={J5_Y + k * 2.54} /></Fragment>)}
    <Text text="brightness" x={RIGHT - 3} y={J5_Y + 3 * 2.54} />
    {["VCC", "RX", "TX", "GND"].map((t, k) => <Fragment key={t}><Text text={t} x={RIGHT - 3.3} y={J6_Y + k * 2.54} /></Fragment>)}
    <Text text="GPS" x={RIGHT - 3} y={J6_Y + 4 * 2.54} />
    {/* Every cable pin named, with the cable's name below */}
    <PinLabels x1={J2_X} y={J_Y - 1.5} nets={J2_PINS} />
    <PinLabels x1={J3_X} y={J_Y - 1.5} nets={J3_PINS} />
    <Text text="J2: cable to display J2" x={J2_X + (J2_PINS.length - 1) * 1.27} y={J_Y + 2.7} />
    <Text text="J3: cable to display J3" x={J3_X + (J3_PINS.length - 1) * 1.27} y={J_Y + 2.7} />
    <Text text="JLCJLCJLCJLC" x={80} y={30} layer="bottom" />
    {/* Where the GPS module lies, as a note: it isn't in the Gerbers. */}
    <pcbnoterect {...at(GPS_X1 - GPS_W / 2, GPS_YC)} width={GPS_W} height={GPS_H} strokeWidth={0.12} isStrokeDashed />
    <pcbnotetext text="GPS module (U7) above the board" {...at(GPS_X1 - GPS_W / 2, GPS_YC - GPS_H / 2 + 1.5)} />
  </board>
)

