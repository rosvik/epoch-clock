/**
 * The clock's circuit, read from tools/netlist.json: the one netlist that both boards and
 * wiring.svg are drawn from. Each part takes its `connections` from here, so a change to
 * the circuit is a change to netlist.json, not to the boards' .tsx files.
 */
import netlist from "../netlist.json" // a link to ../tools/netlist.json, which tsci dev can only serve from inside this folder
import { NODEMCU_PADS } from "./connectors"

/** tscircuit's net names can't start with a digit or contain "+". */
const RENAMED: Record<string, string> = { "+5V": "V5", "3V3": "V3_3" }
export const netName = (name: string) => RENAMED[name] ?? name

/** Parts that plug into a main-board header, pin for pin, instead of sitting on a board. */
const OFF_BOARD: Record<string, string> = { RV1: "J5", U7: "J6" }

/**
 * A pin's key in a part's `connections`. Diodes are named by polarity, since the netlist
 * numbers their pins as KiCad does (1 is the cathode) and tscircuit's pin1 is the anode.
 */
const pinKey = (ref: string, pad: string, name: string) =>
  ref.startsWith("D") ? ({ K: "cathode", A: "anode" } as Record<string, string>)[name] : `pin${pad}`

/** The pads of a netlist pin: the NodeMCU's pins are named, and G is on several pads. */
const padsOf = (ref: string, pin: string): string[] => {
  if (ref !== "J1") return [pin]
  const pads = NODEMCU_PADS[pin]
  if (!pads) throw new Error(`netlist.json: NodeMCU pin ${pin} has no pad in NODEMCU_PADS`)
  return pads
}

const byPart = new Map<string, Record<string, string>>()
for (const net of netlist.nets) {
  if (!net.name) continue // a pin left open
  for (const [ref, pin, name] of net.pins) {
    const part = OFF_BOARD[ref] ?? ref
    const connections = byPart.get(part) ?? {}
    for (const pad of padsOf(ref, pin)) connections[pinKey(part, pad, name)] = `net.${netName(net.name)}`
    byPart.set(part, connections)
  }
}

/** A part's `connections`: each of its connected pins to its net. */
export const wiring = (ref: string) => {
  const connections = byPart.get(ref)
  if (!connections) throw new Error(`netlist.json has no connections for ${ref}`)
  return connections
}

/** A part's pins that the netlist leaves open, for its `noConnect`. */
// Generic so the result takes the pin-name type of the noConnect prop it is passed to.
export const openPins = <P extends string = `pin${number}`>(ref: string, pinCount: number) =>
  Array.from({ length: pinCount }, (_, i) => `pin${i + 1}`).filter((p) => !(p in wiring(ref))) as P[]
