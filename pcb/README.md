# Epoch Clock · circuit boards

Two boards for the clock: a main board with the electronics and a display board with the three displays. Two strips of Dupont jumper wires join them. The circuit is the one in [`wiring.svg`](../wiring.svg), plus headers for the cables between the boards (J2, J3), the pot (J5) and the GPS module (J6).

| Board | Size | Holds |
|---|---|---|
| Main | 99.9 × 79.9 mm | NodeMCU (on female headers), U6 74AHCT125, U1/U2 MAX7219, R1–R5, C1–C6, pin headers J2 (16 pins) and J3 (10 pins) for the cables, a second 5 V input J4 with diodes D1 and D2, header J5 for the brightness pot, female header J6 for an optional GPS module |
| Display | 141.4 × 32 mm | U5 5261AS, U3/U4 5641AS on the front; pin headers J2 and J3 on the back |

Each board's KiCad project also has a schematic, `main/epoch-clock-main.kicad_sch` and `display/epoch-clock-display.kicad_sch`, generated from the same netlist. J2 and J3 appear on both. The main schematic also shows the pot RV1 and the GPS module U7, marked as not on the board, next to the headers they plug into.

Both boards are 2-layer, through-hole only, with M3 mounting holes. The main board is 0.1 mm under 100 × 80 mm in each direction, so the outline line can't push it past JLCPCB's 100 × 100 mm price limit. The display board has to be wider than 100 mm to fit ten digits in a row, so it costs more than the $2 tier.

<div align=center>
  <img width="600px" src="main/render-top.jpg">
  <div>
    <img width="49%" src="display/render-back.jpg">
    <img width="49%" src="display/render-front.jpg">
  </div>
</div>

## Checked against the parts

The boards hard-wire the display pinouts and the NodeMCU's pin rows, so both were checked against the parts on hand before ordering.

1. **Display pinouts.** The pin names in [`tools/netlist.json`](../tools/netlist.json) match the XLITX datasheets ([5641AS](http://www.xlitx.com/datasheet/5641AS.pdf), [5261AS](http://www.xlitx.com/datasheet/5261AS.pdf)) pin for pin, digit commons included: on the 5641AS, pin 1 is e and 12 the leftmost digit; on the 5261AS, pin 1 is c and 8 the left digit. The 5261AS datasheet also covers an 18-pin version; the part on hand has 10 pins in two rows of 5, as the footprint expects. Measured with calipers, the 5641AS is 50.44 × 19.08 mm and the 5261AS 25.09 × 19.08 mm, against 50.3 × 19.0 and 25.0 × 19.0 in the datasheets, so the displays sit 0.34 and 0.36 mm apart on the display board. The pinouts weren't probed with a multimeter; if a display shows wrong segments, see the table under [Bring-up](../README.md#bring-up).
2. **The NodeMCU's pin rows.** The footprint has the rows 27.94 mm (1.1 in) apart, the LoLin V3 size; narrow "Amica" boards (22.86 mm) won't fit. The board on hand measures 27.66 mm between the pin tips, varying by about 0.2 mm along the board, so its headers lean slightly inward. The 1.0 mm holes and the assembly order (plug the female headers onto the NodeMCU, then solder them in) take that up. Its silkscreen next to A0 reads A0, G, VU, as the footprint has it; a board with VU and G swapped would short USB 5 V to ground. The footprint also assumes the first pin is about 10.5 mm from the USB end, measured from a photo, which only affects how far the USB socket sits from the board edge.

Using J4 and USB at the same time depends on the NodeMCU's VIN pin, which hasn't been measured; see [Power](../README.md#power).

## Ordering from JLCPCB

Upload each zip separately at jlcpcb.com (Order now → Add Gerber file):

- `epoch-clock-main-jlcpcb.zip`
- `epoch-clock-display-jlcpcb.zip`

The viewer should show the board as in the renders above. Pick these options and leave the rest at their defaults:

| Option | Choice |
|---|---|
| Base material, layers | FR-4, 2 |
| PCB qty | 5 (the minimum) |
| Delivery format | Single PCB |
| PCB thickness | 1.6 mm |
| PCB colour, silkscreen | Any. Green with white silkscreen is cheapest and fastest. |
| Surface finish | HASL (with lead) or LeadFree HASL |
| Outer copper weight | 1 oz |
| Via covering | Tented |
| Mark on PCB | Order number, specify position. Both boards have a `JLCJLCJLCJLC` placeholder on the back for it. |
| PCB assembly | Off. Everything is through-hole and easy to hand-solder. |

Each zip holds the copper, solder mask, silkscreen and outline Gerbers plus separate plated and non-plated Excellon drill files. They were exported with the settings in JLCPCB's KiCad guide: Protel file extensions, no X2 attributes, and silkscreen clipped by the solder mask.

**Cost.**
- The main board falls in the $2-for-5 tier.
- The display board is priced by size, so expect a few dollars more. JLCPCB's quote shows the exact amount.
- Shipping is usually the biggest part of the bill.
- JLCPCB collects Norway's 25% VAT at checkout, so the carrier won't charge anything on delivery.

## Parts

The IC sockets come with specific LCSC part numbers. The render uses KiCad's generic 3D model of a stamped DIP socket, and the listed sockets are standard versions that fit the same footprint. They cost under $2 at LCSC's prices when checked, though some cheap LCSC parts come in minimum lots of a few pieces.

LCSC can ship the sockets in the same parcel as the JLCPCB boards. Place both orders, then email support@lcsc.com with both order numbers, as described on LCSC's help page "Combine LCSC and JLCPCB Orders in One Shipment".

| Qty | Part | Where | Notes |
|---|---|---|---|
| 1 | NodeMCU LoLin V3 (ESP-12E, CH340) | Main J1 | Already on hand |
| 2 | Female header 1×15, 2.54 mm | Main J1 | The NodeMCU plugs into these |
| 2 | MAX7219CNG | Main U1, U2 | Narrow (0.3 in) DIP-24 |
| 2 | IC socket DIP-24, narrow (0.3 in): BOOMELE IC-24P (Narrow), LCSC **C5302** | Main U1, U2 | Stamped contacts with square holes, like the render. Alternative: Ckmtw Z-ICS0S24P-NG00, LCSC C146581 |
| 1 | 74AHCT125 (for example SN74AHCT125N); 74HCT125 also works | Main U6 | DIP-14 |
| 1 | IC socket DIP-14: BOOMELE IC-14P, LCSC **C2325** | Main U6 | Same series as the DIP-24 sockets |
| 2 | 18 kΩ resistor, ¼ W | Main R1, R2 | 10.16 mm (0.4 in) between holes |
| 3 | 10 kΩ resistor, ¼ W | Main R3, R4, R5 | 10.16 mm between holes |
| 2 | 10 µF electrolytic, 10 V or more, 5 mm diameter, 2.0 mm lead spacing | Main C1, C3 | Polarised |
| 3 | 100 nF ceramic, 5 mm lead spacing | Main C2, C4, C5 | 2.54 mm parts fit if their leads are bent out |
| 1 | 470 µF electrolytic, 10 V or more, low-ESR, 8 mm diameter, 3.5 mm lead spacing | Main C6 | Polarised. Low-ESR series, for example Panasonic FR or Rubycon ZLH |
| 2 | 1N5817 Schottky diode (DO-41) | Main D1, D2 | 10.16 mm between holes |
| 1 | Pin header 1×2, 2.54 mm | Main J4 | Second 5 V input; a supply with Dupont leads plugs straight on |
| 2 | Male pin header 1×16, 2.54 mm, straight | Main J2, display J2 | Already on hand. Cut from 1×40 breakaway strips: two strips make all four cable headers, J4 and J5. |
| 2 | Male pin header 1×10, 2.54 mm, straight | Main J3, display J3 | Already on hand |
| 1 | Male pin header 1×3, 2.54 mm, straight | Main J5 | Already on hand |
| 1 | Potentiometer, 100 kΩ linear (B100K), and a knob | On the box, wired to main J5 | Already on hand. See Brightness pot. |
| 1 | Female header 1×4, 2.54 mm, standard 8.5 mm tall | Main J6 | Optional, for the GPS module |
| 1 | GY-GPS6MV2 GPS module, with its patch antenna | Plugs into main J6 | Already on hand. Optional; see GPS module. |
| 2 | 5641AS | Display U3, U4 | Already on hand |
| 1 | 5261AS (10-pin) | Display U5 | Already on hand |
| 1 | Dupont jumper wire strip, female to female, 2.54 mm, 40 wires | Both cables and the pot | One 40-wire strip makes both cables and the pot's three wires (see Cables). 20 cm is the common length; pick one that reaches between the boards in the box. |
| 8 | M3 screws and standoffs | Mounting holes | |

## Cables

Both cables come from one 40-wire strip of female-to-female Dupont jumpers. Peel off a strip of 16 wires for J2 and a strip of 10 for J3. Keep each strip joined. The colours repeat every ten wires, so a joined strip is the easiest way to keep the order.

Each header is a single row, so a strip plugs straight on: wire N goes on pin N at both ends. Pin 1 is the square pad at the left end, labelled D on both boards; on the display board that is the left end as seen from the back. Put the same colour on pin 1 at both ends, then check two or three wires by their pin labels, which are the same on both boards.

Dupont plugs have no key, so nothing stops a strip going on backwards or one pin off. The cables carry no power or ground, so a wrong plug shows scrambled or missing segments; it doesn't short the supply. Dupont plugs hold by friction only. Once the clock works, a strip of tape or a dab of hot glue along each row keeps them on.

The cables carry only the MAX7219 segment and digit lines:

| Pin | J2 (U1) | J3 (U2) |
|---|---|---|
| 1 | SEG D | SEG D |
| 2 | DIG0 | DIG0 |
| 3 | SEG DP | SEG DP |
| 4 | DIG4 | SEG E |
| 5 | SEG E | SEG C |
| 6 | DIG6 | SEG G |
| 7 | SEG C | SEG B |
| 8 | DIG2 | SEG F |
| 9 | SEG G | SEG A |
| 10 | DIG3 | DIG1 |
| 11 | SEG B | |
| 12 | DIG7 | |
| 13 | SEG F | |
| 14 | DIG5 | |
| 15 | SEG A | |
| 16 | DIG1 | |

The order looks random but keeps the main board's tracks short: it alternates between the MAX7219's two pin rows.

## Brightness pot

The pot mounts on the box, and three wires join it to J5 on the main board: pot pin 1 to J5 pin 1 (GND), the middle pin to pin 2 (POT), pin 3 to pin 3 (3V3). Clockwise is then brighter. Peel three wires off the spare part of the Dupont strip. Panel pots usually have solder lugs that a Dupont plug won't grip. Cut the wires, solder the cut ends to the lugs and plug the other ends onto J5.

[Brightness](../README.md#brightness) explains which pin is which, and why the B100K is the one to use.

## GPS module

The GY-GPS6MV2 is optional. Without it, J6 stays empty.

The module plugs straight into J6 by its own male pins: top to bottom VCC, RX, TX, GND, as labelled next to J6. It then lies over the board to the left of J6, about 11 mm up, above most of U2's lower pin row, with its far edge over the right end of U1. The board's fabrication layer (F.Fab, not in the Gerbers) shows the outline in KiCad. That outline assumes the pins are centred on one of the module's short edges, about 2 mm in from it.

- **Sides:** the module measures 26.3 × 35.3 mm. J6 sits midway between the Dupont plugs on J5 and those on J3, so the module clears both by about 3.4 mm, and the bottom-right mounting hole by about 3 mm.
- **Height:** a standard 8.5 mm female header plus the 2.5 mm plastic strip on the module's pins puts its underside about 11 mm up. The tallest part under it is U2 in its socket, at roughly 8–9 mm. That leaves 2–3 mm, minus anything on the module's underside, so check the gap with the module plugged in. A taller female header gives more room.
- **Support:** the module hangs from one row of four pins. A pad of double-sided foam tape on top of U2 steadies its far end and keeps its solder joints off the chip.
- **On a cable instead:** if it doesn't fit, or the antenna needs a better spot, four female-to-female Dupont wires join J6 to the module, wire N to pin N, like the pot on J5.
- **Reception:** on the board, the patch antenna sits just above the MAX7219s and the display cables, which switch fast and can add noise. If reception is poor, compare it with the module on a cable away from the board. [`gps-test`](../sketches/gps-test/) shows the signal strength, and [GPS](../README.md#gps) covers where to put the antenna.

## Assembly

**Main board.** Solder the lowest parts first.
1. Resistors and ceramic capacitors.
2. The DIP sockets, notch to the left to match the silkscreen. Pin 1 is the square pad at the bottom left.
3. The electrolytics: the + lead goes in the square pad marked +. The diodes: the banded end goes in the square pad marked K.
4. The pin headers J2, J3, J4 and J5, and the female header J6, plastic on the top side.
5. The NodeMCU's female headers: plug them onto the NodeMCU, set it in place and solder, so they line up.

The NodeMCU goes in component side up, with its USB socket at the board's top edge, opposite the display cables.

**Display board.**
1. Put the two pin headers in from the back, plastic strip on the back, and solder them on the front, in the strip below the displays.
2. Then fit the displays on the front, decimal points at the bottom right. Pin 1 is the square pad at the bottom left of each display.
3. Trim the display leads on the back.

Then follow [Bring-up](../README.md#bring-up).

## What was checked

- **KiCad's design rules check:** 0 findings on both boards at every severity, including warnings, and 0 unconnected items. The check uses KiCad's default rules (0.2 mm clearance, 0.5 mm to the board edge), which are well within JLCPCB's limits. The one custom rule (`*.kicad_dru`) lets a GND pad's thermal relief have a single spoke, because every GND pad also has a track.
- **Both boards together:** [`tools/verify_boards.py`](../tools/verify_boards.py) reads both board files, joins J2 and J3 pin for pin as the cables do, and compares the result with the clock's netlist, [`tools/netlist.json`](../tools/netlist.json), with J5 standing in for the pot and J6 for the GPS module. All 43 nets match.
- **Schematics:** KiCad's electrical rules check gives 0 findings on both schematics at every severity. [`tools/verify_schematics.py`](../tools/verify_schematics.py) compares KiCad's netlist export of the two schematics with `netlist.json` the same way: all 43 nets match. The design rules check also runs KiCad's schematic parity test, which compares each board's footprints, values and pad nets with its schematic: 0 differences on both boards.
- **Hole counts:** the drill files match the parts, for example 84 × 0.8 mm holes on the main board for the DIP sockets, resistors and capacitors.
- **Copper keep-out:** nothing is under the ESP-12E antenna on either layer, so the main board's ground copper doesn't detune it.
- **Gerber zips:** re-exported from the board files and compared with the zips in `pcb/`: identical apart from timestamps.

Not checked: the displays' pinouts with a multimeter (only against the datasheets; see [Checked against the parts](#checked-against-the-parts)), where the GPS module's pins sit on its edge, and their order, against the J6 layout, the NodeMCU's VIN pin ([Power](../README.md#power)), and JLCPCB's own production review, which runs when you upload.

## Editing and rebuilding

Open `main/epoch-clock-main.kicad_pro` or `display/epoch-clock-display.kicad_pro` in KiCad 10. The custom footprints (NodeMCU, 5261AS) are in `epoch-clock.pretty`, and the custom symbols (NodeMCU, 5261AS, GPS module) are in `epoch-clock.kicad_sym`.

The scripts in [`tools/`](../tools/) generate both boards and both schematics from the netlist. `tools/build_pcb.sh` rebuilds them, re-runs every check above and rewrites the zips and renders; see the [tools README](../tools/README.md). A rebuild overwrites hand edits to the boards and the schematics. The schematics are a view of the netlist: change the circuit in `netlist.json`, not in the schematic editor. Each footprint is linked to its schematic symbol, so Update PCB from Schematic (F8) finds the existing footprints instead of adding new ones. After editing a board in KiCad, export its Gerbers from KiCad instead, with the settings under [Ordering from JLCPCB](#ordering-from-jlcpcb).
