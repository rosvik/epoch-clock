# Epoch Clock: working context

Epoch Clock shows Unix time (seconds since 1970-01-01 UTC) on ten seven-segment digits. This file records the decisions, sources and open items behind the build sheet, so work can continue on another machine. The build sheet holds the wiring, schematic, power budget and code sketches: https://claude.ai/code/artifact/4769fcd8-57f2-4a71-8796-88bad23130a9 (private to the owner). To change it from a new Claude session, give Claude that URL so it reads the page and republishes it at the same link.

## Hardware on hand

| Part | Status |
|---|---|
| Mega+WiFi R3 (RobotDyn-style: ATmega2560 + ESP8266, CH340G, silkscreen "DC:7-16V") | Used as the controller |
| 2 × 5641AS, red, 4-digit, common cathode | Used, places 10⁷–10⁰ |
| 1 × 5261AS, red, 2-digit, common cathode, 10-pin | Used, places 10⁹–10⁸ |
| NodeMCU ESP8266 (CH340), the board in `../ntp` | Not used |
| 2 × 5641BS, red, 4-digit, common anode | Not used: the MAX7219 only drives common cathode |
| 2 × SM620561B, blue, 1-digit, common cathode | Not used, replaced by the 5261AS |

Still to buy: 2 × MAX7219CNG, 2 × 18 kΩ, 2 × 10 µF, 2 × 100 nF, and a 9–12 V, 1 A or larger barrel adapter.

## Design decisions

- **MAX7219 over direct drive or 74HC595s.** A digit's common carries up to about 160 mA, far over an ATmega pin's 40 mA. Direct drive would need a transistor per digit plus software refresh. An earlier 74HC595 project is in `../sevensegment`.
- **8 + 2 split across the chips.** A display's digits share segment pins, so each display must sit on one chip. A 6 + 4 split, with both scan limits set to 6, would also work. It gives 1/6 duty (brighter at the same current) but makes the digit-to-chip mapping non-contiguous.
- **Both chips scan 8 digits** with the same 18 kΩ ISET resistor. Every digit then gets the same duty cycle and current and matches in brightness. The MAX7219 datasheet warns that scan limits of 3 or fewer need a lower segment current.
- **No level shifter.** The Mega's 5 V logic meets the MAX7219's 3.5 V input-high minimum. A NodeMCU at 3.3 V needed a 74AHCT125, so the earlier design included one.
- **The ESP8266 sends seconds since epoch over Serial3** once a second. The Mega parses it with `parseInt()` and ignores values below 1700000000, which filters out the ESP8266 boot log.

## Unverified assumptions

- **DIP switch table** (run: 1–4 ON; Mega upload: 3–4 ON; ESP8266 upload: 5–7 ON) comes from reseller listings. Some board revisions differ, for example needing DIP 6 ON to upload to the Mega.
- **5 V regulator rating** of 800 mA comes from one reseller, not RobotDyn. The regulator is assumed to be a switching type because the photo shows an inductor next to it. If it is linear, 12 V input overheats it, so use 9 V until checked.
- **Display pinouts** come from the XLITX datasheets and haven't been measured. The 5641AS pinout is taken from the 5641BS datasheet, which shares it, and matches KiCad's CC56-12EWA symbol. The 5261AS pinout is from the 10-pin variant's page. Check each with a multimeter in diode mode before soldering.

## Firmware status

No clock firmware exists in the repo yet; the code exists only as sketches on the build sheet. `../ntp/ntp.ino` is the starting point for the ESP8266 side. Its `loop()` must print `time(nullptr)` as a plain number instead of a formatted local time. The Mega side needs the LedControl library, created as `LedControl lc(12, 11, 10, 2)`. Device 0 is the chip wired to the Mega.

## KiCad project

`kicad/` holds the schematic and two custom symbols: the board header (J1) and the 5261AS. Edit the schematic in KiCad. A one-off script generated it and is not kept.

KiCad 10 installs with `brew install --cask kicad`, which asks for a sudo password. The CLI is at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`. Useful commands, run from `kicad/`:

```sh
kicad-cli sch erc --severity-all epoch-clock.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o epoch-clock.net epoch-clock.kicad_sch
kicad-cli sch export bom --fields 'Reference,Value,Footprint,${QUANTITY}' --group-by Value -o bom.csv epoch-clock.kicad_sch
kicad-cli sch export svg -e -b -n -o out epoch-clock.kicad_sch
```

The build sheet embeds the schematic as inline SVG, post-processed from the black-and-white export above:
- `viewBox` cropped to `36 40 312 166` (millimetres), which leaves out the sheet notes.
- `#000000` replaced with `currentColor` so the drawing follows the page theme.
- Stroke widths mapped from mm to screen pixels (0.1524→1, 0.254→1.4, 0.508→2) and drawn with `vector-effect: non-scaling-stroke`, so lines stay thin when zoomed.
- Coordinates rounded to two decimals, and consecutive text stroke paths merged, to keep the page small.
