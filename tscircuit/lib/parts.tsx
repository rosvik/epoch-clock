import type { ChipProps } from "tscircuit"
import { NODEMCU_PIN_LABELS } from "./connectors"
import { CC56Footprint, Display5261Footprint, NodeMCUFootprint, dipSocketFootprint } from "./footprints"

/**
 * Footprints. The kicad: footprints come from KiCad's standard libraries; the NodeMCU,
 * 5261AS, 5641AS and DIP sockets are in footprints.tsx.
 */
export const FP = {
  // KiCad's DIP-14 and DIP-24 sockets with long pads, written out (see footprints.tsx)
  DIP14: dipSocketFootprint(14),
  DIP24: dipSocketFootprint(24),
  R_AXIAL: "kicad:Resistor_THT/R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
  CP_5MM: "kicad:Capacitor_THT/CP_Radial_D5.0mm_P2.00mm",
  CP_6MM: "kicad:Capacitor_THT/CP_Radial_D6.3mm_P2.50mm",
  CP_8MM: "kicad:Capacitor_THT/CP_Radial_D8.0mm_P3.50mm",
  C_DISC: "kicad:Capacitor_THT/C_Disc_D5.0mm_W2.5mm_P5.00mm",
  SOCKET_1X04: "kicad:Connector_PinSocket_2.54mm/PinSocket_1x04_P2.54mm_Vertical",
  // KiCad's DO-41 pads, holes and pitch, but both pads round where KiCad's cathode pad is
  // square. With KiCad's footprint, or any footprint other than a footprinter string, a
  // diode loses its schematic symbol once another part uses a kicad: footprint
  // (tscircuit 0.0.3346). Pin 1 is the anode. silkscreen().Diode draws the outline the
  // footprinter leaves out (nosilkscreen).
  DO41: "axial_p10.16mm_id1.1mm_od2.2mm_nosilkscreen",
  header: (n: number) =>
    `kicad:Connector_PinHeader_2.54mm/PinHeader_1x${String(n).padStart(2, "0")}_P2.54mm_Vertical`,
} as const

/** KiCad's 3D model of a DIP socket, from tscircuit's copy of KiCad's library. */
const dipSocketModel = (n: number) => {
  const base = `https://kicad-mod-cache.tscircuit.com/Package_DIP/DIP-${n}_W7.62mm_Socket_LongPads`
  return { stepUrl: `${base}.step`, wrlUrl: `${base}.wrl` }
}

// ---------------------------------------------------------------- MAX7219
const max7219Pins = {
  pin1: "DIN", pin2: "DIG0", pin3: "DIG4", pin4: "GND1", pin5: "DIG6", pin6: "DIG2",
  pin7: "DIG3", pin8: "DIG7", pin9: "GND2", pin10: "DIG5", pin11: "DIG1", pin12: "LOAD",
  pin13: "CLK", pin14: "SEG_A", pin15: "SEG_F", pin16: "SEG_B", pin17: "SEG_G", pin18: "ISET",
  pin19: "V_PLUS", pin20: "SEG_C", pin21: "SEG_E", pin22: "SEG_DP", pin23: "SEG_D", pin24: "DOUT",
} as const

/** MAX7219CNG LED driver, narrow DIP-24, in a socket. */
export const MAX7219 = (props: ChipProps<typeof max7219Pins>) => (
  <chip
    manufacturerPartNumber="MAX7219CNG"
    footprint={FP.DIP24}
    cadModel={dipSocketModel(24)}
    pinLabels={max7219Pins}
    schPinArrangement={{
      leftSide: { direction: "top-to-bottom", pins: ["V_PLUS", "ISET", "DIN", "CLK", "LOAD", "DOUT", "GND1", "GND2"] },
      rightSide: {
        direction: "top-to-bottom",
        pins: ["SEG_A", "SEG_B", "SEG_C", "SEG_D", "SEG_E", "SEG_F", "SEG_G", "SEG_DP",
          "DIG0", "DIG1", "DIG2", "DIG3", "DIG4", "DIG5", "DIG6", "DIG7"],
      },
    }}
    pinAttributes={{ V_PLUS: { requiresPower: true }, GND1: { requiresGround: true }, GND2: { requiresGround: true } }}
    {...props}
  />
)

// ---------------------------------------------------------------- 74AHCT125
const ahct125Pins = {
  pin1: "1OE", pin2: "1A", pin3: "1Y", pin4: "2OE", pin5: "2A", pin6: "2Y", pin7: "GND",
  pin8: "3Y", pin9: "3A", pin10: "3OE", pin11: "4Y", pin12: "4A", pin13: "4OE", pin14: "VCC",
} as const

/** 74AHCT125 quad buffer, DIP-14, in a socket: lifts the NodeMCU's 3.3 V signals to 5 V. */
export const AHCT125 = (props: ChipProps<typeof ahct125Pins>) => (
  <chip
    manufacturerPartNumber="SN74AHCT125N"
    footprint={FP.DIP14}
    cadModel={dipSocketModel(14)}
    pinLabels={ahct125Pins}
    schPinArrangement={{
      leftSide: { direction: "top-to-bottom", pins: ["VCC", "1A", "2A", "3A", "4A", "1OE", "2OE", "3OE", "4OE"] },
      rightSide: { direction: "top-to-bottom", pins: ["1Y", "2Y", "3Y", "4Y", "GND"] },
    }}
    pinAttributes={{ VCC: { requiresPower: true }, GND: { requiresGround: true } }}
    {...props}
  />
)

// ---------------------------------------------------------------- NodeMCU
/** NodeMCU LoLin V3 (ESP-12E, CH340) on two 1x15 female headers. */
const nodemcuPinAttributes: NonNullable<ChipProps["pinAttributes"]> = {}
for (const l of Object.values(NODEMCU_PIN_LABELS)) {
  if (l.startsWith("G_")) nodemcuPinAttributes[l] = { providesGround: true }
  else if (l.startsWith("3V") || l === "VU") nodemcuPinAttributes[l] = { providesPower: true }
  else if (l === "VIN") nodemcuPinAttributes[l] = { requiresPower: true }
}

export const NodeMCU = (props: ChipProps) => (
  <chip
    manufacturerPartNumber="NodeMCU LoLin V3"
    footprint={NodeMCUFootprint}
    pinLabels={NODEMCU_PIN_LABELS}
    pinAttributes={nodemcuPinAttributes}
    // Schematic: the pins the clock uses face the rest of the circuit, ground below,
    // and the unused pins to the left.
    schPinArrangement={{
      rightSide: { direction: "top-to-bottom", pins: ["VU", "VIN", "3V_10", "D6", "D7", "D5", "D1", "D2", "A0"] },
      bottomSide: { direction: "left-to-right", pins: ["G_2", "G_9", "G_17", "G_21", "G_29"] },
      leftSide: {
        direction: "top-to-bottom",
        pins: ["3V_1", "3V_20", "TX", "RX", "D8", "D4", "D3", "D0", "RST", "EN", "SK", "SD", "SC", "S1", "S2", "S3"],
      },
    }}
    // The micro-USB socket overhangs the board's top edge by about a millimetre.
    allowOffBoard
    {...props}
  />
)

// ---------------------------------------------------------------- displays
const display5641Pins = {
  pin1: "e", pin2: "d", pin3: "DPX", pin4: "c", pin5: "g", pin6: "CC4",
  pin7: "b", pin8: "CC3", pin9: "CC2", pin10: "f", pin11: "a", pin12: "CC1",
} as const

/** XLITX 5641AS, 0.56 in four-digit common-cathode display, on KiCad's CC56-12 pads. */
export const Display5641 = (props: ChipProps<typeof display5641Pins>) => (
  <chip
    manufacturerPartNumber="5641AS"
    footprint={CC56Footprint}
    pinLabels={display5641Pins}
    schPinArrangement={{
      leftSide: { direction: "top-to-bottom", pins: ["a", "b", "c", "d", "e", "f", "g", "DPX"] },
      rightSide: { direction: "top-to-bottom", pins: ["CC1", "CC2", "CC3", "CC4"] },
    }}
    {...props}
  />
)

const display5261Pins = {
  pin1: "c", pin2: "DP", pin3: "e", pin4: "d", pin5: "g", pin6: "f", pin7: "CC2", pin8: "CC1", pin9: "b", pin10: "a",
} as const

/** XLITX 5261AS, 0.56 in two-digit common-cathode display, 10-pin version. */
export const Display5261 = (props: ChipProps<typeof display5261Pins>) => (
  <chip
    manufacturerPartNumber="5261AS"
    footprint={Display5261Footprint}
    pinLabels={display5261Pins}
    schPinArrangement={{
      leftSide: { direction: "top-to-bottom", pins: ["a", "b", "c", "d", "e", "f", "g", "DP"] },
      rightSide: { direction: "top-to-bottom", pins: ["CC1", "CC2"] },
    }}
    {...props}
  />
)
