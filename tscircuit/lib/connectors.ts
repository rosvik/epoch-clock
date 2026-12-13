/**
 * Pin maps shared by both boards.
 *
 * The cable header is a single row of male pins. A strip of female-to-female Dupont
 * wires joins pin N to pin N, so both boards use the same map.
 *
 * The cable carries the MAX7219s' supply and their three logic lines. Each logic line
 * runs between two supply wires, which screen it, and the order is a palindrome in
 * kind: a plug turned round swaps DIN and CLK but puts 5 V on 5 V and GND on GND, and a
 * plug one pin off puts 5 V on a logic pin, never on GND. Two wires each for 5 V and GND
 * share up to about 0.6 A at full brightness.
 */

/** J2: 5 V, ground, and the buffered DIN, CLK and LOAD from U6 (through R6-R8). */
export const J2_PINS = ["GND", "DIN", "V5", "LOAD", "V5", "CLK", "GND"] as const

/** Short pin label for silkscreen: V5 -> 5V, anything else as it is. */
export const label = (net: string) => (net === "V5" ? "5V" : net)

/** A cable header's pin names: its labels, with repeated ones numbered (GND_1, GND_2,
 * ...), since tscircuit needs each port name to be unique. */
export const pinLabels = (nets: readonly string[]) => {
  const seen: Record<string, number> = {}
  return nets.map((n) =>
    nets.filter((m) => m === n).length > 1 ? `${n}_${(seen[n] = (seen[n] ?? 0) + 1)}` : n,
  )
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
