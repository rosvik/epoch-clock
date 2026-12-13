/**
 * Pin maps shared by both boards.
 *
 * Each cable header is a single row of male pins. A strip of female-to-female
 * Dupont wires joins pin N to pin N, so both boards use the same map. The order
 * alternates between the MAX7219's two pin rows, which keeps the main board's
 * tracks short.
 *
 * A ground wire leads each group of four or five signal wires. The LED current returns
 * through the digit wires, not through these, so they carry no current: they only
 * screen the signal wires from each other and from the GPS module. On the display
 * board they join its ground pours.
 */

/** J2: MAX7219 U1 to the two 5641AS (U3, U4). */
export const J2_PINS = [
  "GND", "U1_SEG_D", "U1_DIG0", "U1_SEG_DP", "U1_DIG4",
  "GND", "U1_SEG_E", "U1_DIG6", "U1_SEG_C", "U1_DIG2",
  "GND", "U1_SEG_G", "U1_DIG3", "U1_SEG_B", "U1_DIG7",
  "GND", "U1_SEG_F", "U1_DIG5", "U1_SEG_A", "U1_DIG1",
] as const

/** J3: MAX7219 U2 to the 5261AS (U5). */
export const J3_PINS = [
  "GND", "U2_SEG_D", "U2_DIG0", "U2_SEG_DP", "U2_SEG_E", "U2_SEG_C",
  "GND", "U2_SEG_G", "U2_SEG_B", "U2_SEG_F", "U2_SEG_A", "U2_DIG1",
] as const

/** Short pin label for silkscreen: U1_SEG_DP -> DP, U1_DIG3 -> DIG3, GND -> GND. */
export const label = (net: string) =>
  net.includes("_") ? net.split("_").slice(1).join("_").replace("SEG_", "") : net

/** A cable header's pin names: its short labels, with the ground pins numbered (GND1,
 * GND2, ...), since tscircuit needs each port name to be unique. */
export const pinLabels = (nets: readonly string[]) => {
  let ground = 0
  return nets.map((n) => (n === "GND" ? `GND${++ground}` : label(n)))
}

/** `connections` for a cable header: pin N to the Nth net of the map. */
export const headerConnections = (nets: readonly string[]) =>
  Object.fromEntries(nets.map((n, i) => [`pin${i + 1}`, `net.${n}`]))

/**
 * The NodeMCU LoLin V3's pins in pad order, both from the USB end: pads 1-15 are
 * the left column, 16-30 the right. G and 3V appear more than once, so their
 * labels carry the pad number.
 */
export const NODEMCU_LEFT = ["3V", "G", "TX", "RX", "D8", "D7", "D6", "D5", "G", "3V", "D4", "D3", "D2", "D1", "D0"]
export const NODEMCU_RIGHT = ["VIN", "G", "RST", "EN", "3V", "G", "SK", "SD", "SC", "S1", "S2", "S3", "VU", "G", "A0"]
const PAD_NAMES = [...NODEMCU_LEFT, ...NODEMCU_RIGHT]
/** The NodeMCU footprint's pad numbers for the pins the clock uses. The three 3V pads are
 * joined on the NodeMCU, so the board uses one of them. */
export const NODEMCU_PADS: Record<string, string[]> = {
  D7: ["6"], D6: ["7"], D5: ["8"], VU: ["28"], VIN: ["16"], G: ["2", "9", "17", "21", "29"],
  "3V": ["10"], A0: ["30"], D2: ["13"], D1: ["14"],
}

export const NODEMCU_PIN_LABELS: Record<string, string> = Object.fromEntries(
  PAD_NAMES.map((name, i) => {
    const repeated = PAD_NAMES.filter((n) => n === name).length > 1
    return [`pin${i + 1}`, repeated ? `${name}_${i + 1}` : name]
  }),
)
