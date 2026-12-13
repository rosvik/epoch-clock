# Epoch Clock

Epoch Clock shows Unix time, the seconds since 1970-01-01 00:00 UTC, on ten seven-segment digits. A NodeMCU (ESP8266) joins WiFi, syncs over NTP and drives the digits through two daisy-chained MAX7219 display drivers. A knob sets the brightness. An optional GPS module can sit alongside as a second time source.

Status: designed but not yet built. The firmware compiles but hasn't run on hardware, and the circuit boards haven't been ordered.

| Path | Contents |
|---|---|
| [`wiring.svg`](wiring.svg) | Every pin connection, including R1–R8, C1–C7, D1–D2, the brightness pot RV1, the GPS module U7 and the 74AHCT125 |
| [`sketches/`](sketches/) | The clock firmware, a GPS test and a display test, and how to build and flash them |
| [`tscircuit/`](tscircuit/) | Main board and display board for JLCPCB, in tscircuit: Gerber zips, renders, parts list, ordering, cable and assembly |
| [`tools/`](tools/) | The netlist both boards are built from, and the script that draws `wiring.svg` from it |

![](wiring.svg)

## Still to do

1. Add a input button (on board and wireable) to use as a WiFi reset, or e.g. to switch clock modes. If the button is held down, a WiFi network should be created, that gives access to a web page where the user can select a network and enter its password. Figure out how to store credentials.
2. Order the boards, and the parts in the [parts list](tscircuit/README.md#parts) not marked as on hand.
3. Assemble the boards ([Assembly](tscircuit/README.md#assembly)) and follow [Bring-up](#bring-up).
4. Use the GPS module as a time source in the [firmware](sketches/epoch-clock/). So far it syncs only over NTP.

## How it works

<img width="500px" src="tscircuit/renders/main-top.jpg">

- The NodeMCU's D7, D5 and D6 send DIN, CLK and LOAD through U6, a 74AHCT125, which lifts the 3.3 V signals to 5 V. R3–R5 hold those three lines steady while the NodeMCU boots.
- A 7-wire cable takes the three lines, through R6–R8, and 5 V and ground to the display board, which carries both MAX7219s.
- U1 drives the two 4-digit displays U3 and U4, places 10⁷–10⁰. Its DOUT feeds U2, which drives the 2-digit display U5, places 10⁹–10⁸.
- RV1, a pot on A0, sets the brightness.
- U7, the optional GPS module, talks to D1 and D2 over a software serial port.
- 5 V comes from the NodeMCU's USB socket, from J4, or both; see [Power](#power).

The [firmware](sketches/epoch-clock/) covers the software side.

### Design decisions

- **MAX7219s rather than direct drive or 74HC595s.** A digit's common carries up to about 160 mA, far more than a microcontroller pin can supply. Direct drive would need a transistor per digit plus software refresh. The MAX7219 multiplexes the digits and sets the segment current itself. It only drives common-cathode displays.
- **8 + 2 split across the chips.** A display's digits share segment pins, so each display must sit on one chip. A 6 + 4 split, with both scan limits set to 6, would also work. It gives 1/6 duty (brighter at the same current) but makes the digit-to-chip mapping non-contiguous.
- **Both chips scan 8 digits** with the same 18 kΩ ISET resistor. Every digit then gets the same duty cycle and current and matches in brightness. The MAX7219 datasheet warns that scan limits of 3 or fewer need a lower segment current.
- **A level shifter, U6.** A MAX7219 running on 5 V needs at least 3.5 V to read a logic high. The ESP8266 outputs 3.3 V. Wired directly, it often works anyway, but it's below spec, and failures show up as random segments. The 74AHCT125 runs on 5 V and reads anything above 2 V as high, so it turns the 3.3 V signals into clean 5 V ones. A 74HCT125 has the same pinout and input threshold and works too.
- **The MAX7219s on the display board.** Next to the displays, the chips need only five nets from the main board: DIN, CLK, LOAD, 5 V and ground. That takes 7 wires, where driving the displays from the main board took 26 segment and digit lines. The multiplexed LED current, which switches by hundreds of mA thousands of times a second, then stays on the display board, away from the GPS module.
- **Series resistors on U6's outputs, R6–R8.** The 74AHCT125 switches in a few nanoseconds, and an unterminated 20 cm wire rings at edges that fast; a ringing CLK line can clock a MAX7219 twice. 330 Ω with the cable's capacitance slows each edge to around 10 ns, still far faster than the bit-banged clock needs. They also limit the current to 15 mA if a plug goes on one pin off and puts a supply wire on a logic line.
- **Pull resistors on U6's inputs, R3–R5.** The ESP8266 doesn't drive D5, D6 and D7 until the firmware starts, so during reset, boot and flashing U6's inputs would float and could pass on noise. A stray clock edge followed by a LOAD edge latches whatever is in a MAX7219's shift register: display-test mode, for example, lights every LED at full current. R3 and R4 hold CLK and DIN low, and R5 holds LOAD high, so nothing shifts and nothing latches. At 10 kΩ they draw at most 0.33 mA from a pin.

### The NodeMCU

The board is NodeMCU-style, with an ESP-12E module and a CH340C USB-serial chip, in the wide "LoLin V3" layout. That layout has VU (USB 5 V) and G next to A0, where Amica-style boards have RSV pins instead. The diagram draws it from the component side with USB at the top, using the silkscreen labels. The board is about 31 mm wide, which covers both halves of a standard breadboard, so use two breadboards side by side or jumper wires to its pins.

## Parts

| Ref | Part | Notes |
|---|---|---|
| J1 | NodeMCU, ESP-12E, CH340, LoLin V3 layout | See [The NodeMCU](#the-nodemcu) |
| U1, U2 | MAX7219CNG, DIP-24 | Display drivers |
| U3, U4 | 5641AS, red, 4-digit, common cathode | Places 10⁷–10⁰ |
| U5 | 5261AS, red, 2-digit, common cathode, 10-pin | Places 10⁹–10⁸ |
| R1, R2 | 18 kΩ | Set the MAX7219s' segment current |
| R3, R4, R5 | 10 kΩ | Hold U6's inputs while the NodeMCU boots: R3 and R4 to GND, R5 to 3.3 V |
| R6, R7, R8 | 330 Ω | In series with LOAD, DIN and CLK, at U6's outputs |
| C1, C3 | 10 µF electrolytic | Supply decoupling, one pair per MAX7219 |
| C2, C4 | 100 nF ceramic | |
| U6 | 74AHCT125, DIP-14 (for example SN74AHCT125N) | Level shifter |
| C5 | 100 nF ceramic | Across U6 pins 14 and 7, right at the chip |
| C6 | 470 µF electrolytic, low-ESR | Bulk capacitor on the 5 V rail; see [Power](#power) |
| C7 | 220 µF electrolytic, low-ESR | Bulk capacitor at the display board's end of the cable; see [Power](#power) |
| D1, D2 | 1N5817 Schottky diode | Join the two 5 V inputs; see [Power](#power) |
| J4 | 2-pin header, 2.54 mm | Second 5 V input |
| RV1 | Potentiometer, 100 kΩ linear (marked B100K) | Brightness; see [Brightness](#brightness) |
| U7 | GY-GPS6MV2 GPS module (u-blox NEO-6M) with its patch antenna | Optional; see [GPS](#gps) |
| | 5 V USB charger, 1 A or more, and a micro-USB cable, or any 5 V supply on J4 | |

Built on the circuit boards, the clock also needs IC sockets, headers and Dupont cables; the [boards' parts list](tscircuit/README.md#parts) has all of them.

## Wiring

[`wiring.svg`](wiring.svg) shows every connection. The dashed lines carry 3.3 V logic: the signals before U6, and the GPS module's. In the tables, D1 and D2 next to "NodeMCU" are its pins; on their own they are the diodes.

**NodeMCU to U6 and the supply rails**

| NodeMCU pin | GPIO | Goes to | Signal |
|---|---|---|---|
| D7 | 13 | U6 pin 5 (2A), and R4 to GND | DIN |
| D5 | 14 | U6 pin 9 (3A), and R3 to GND | CLK |
| D6 | 12 | U6 pin 2 (1A), and R5 to 3V | LOAD |
| VU | | D2 anode; D2's cathode feeds the 5 V rail | USB 5 V |
| VIN | | J4 pin 1 | 5 V from J4 |
| G | | GND rail | GND |
| 3V | | RV1 pin 3, U7 VCC, R5 | 3.3 V for the pot, the GPS module and R5 |
| A0 | ADC | RV1 pin 2 (wiper) | Brightness |
| D2 | 4 | U7 TX | Serial from the GPS module |
| D1 | 5 | U7 RX | Serial to the GPS module |

**Brightness pot**

| Pin | Goes to |
|---|---|
| RV1 pin 1 | GND |
| RV1 pin 2 (wiper, the middle pin) | NodeMCU A0 |
| RV1 pin 3 | NodeMCU 3V (any of the three) |

**GPS module (optional)**

| Pin | Goes to |
|---|---|
| U7 VCC | NodeMCU 3V |
| U7 RX | NodeMCU D1 |
| U7 TX | NodeMCU D2 |
| U7 GND | GND |

On the main board, J6 makes these four connections; see [GPS module](tscircuit/README.md#gps-module).

**Second 5 V input**

| Pin | Goes to |
|---|---|
| J4 pin 1 (+5V) | D1 anode and NodeMCU VIN |
| J4 pin 2 (GND) | GND rail |
| D1 cathode (banded end) | 5 V rail |
| D2 cathode (banded end) | 5 V rail |

**U6 to the MAX7219s and the rails**

| U6 pin | Goes to | Why |
|---|---|---|
| 6 (2Y) | R7, then over the cable to U1 pin 1 | DIN |
| 8 (3Y) | R8, then over the cable to U1 pin 13, U2 pin 13 | CLK |
| 3 (1Y) | R6, then over the cable to U1 pin 12, U2 pin 12 | LOAD |
| 14 (VCC) | 5 V | Supply |
| 7 (GND) | GND | Supply |
| 1, 4, 10 (1OE, 2OE, 3OE) | GND | Active-low enables: channels 1–3 on |
| 13 (4OE), 12 (4A) | 5 V | Channel 4 unused: output off, input tied high |
| 11 (4Y) | Nothing | |

The channels look shuffled (DIN on channel 2, LOAD on channel 1) because this assignment keeps the drawn wires from crossing. Any channel works electrically.

U1 DOUT (pin 24) feeds U2 DIN (pin 1) directly. Nothing goes from the 5 V side back to the ESP8266 (U2's DOUT is unconnected), so none of its pins ever see 5 V.

**Pin choice.**
- D7, D5 and D6 have no role during boot.
- D2 and D1 carry the GPS module's serial link. They also have no role during boot, and they have interrupts, which the software serial port needs. That leaves D0 as the only free pin, and it has no interrupt.
- D3 (GPIO0), D4 (GPIO2) and D8 (GPIO15) set the boot mode. The GPS module's TX idles high, which on D8 would stop the board from booting. TX and RX carry the USB serial link, and SK, SD, SC and S1–S3 are wired to the flash chip.
- D7 and D5 are the hardware-SPI MOSI and SCK pins, so a hardware-SPI driver could replace the bit-banged one later. LOAD would then have to move off D6, which is MISO, for example to D0.

### Complete connection list

The display pin names follow the XLITX datasheets, and the list was checked against them pin for pin (see [Checked against the parts](tscircuit/README.md#checked-against-the-parts)). C1, C3, C6 and C7 are polarised. [`tools/netlist.json`](tools/netlist.json) holds the same list for the scripts.

| Net | Connects |
|---|---|
| +5V | D1 cathode, D2 cathode, U6.12 (4A), U6.13 (4OE), U6.14 (VCC), U1.19 (V+), U2.19 (V+), R1, R2, C1+, C2, C3+, C4, C5, C6+, C7+ |
| USB_5V | J1 VU, D2 anode |
| EXT_5V | J4.1 (+5V), D1 anode, J1 VIN |
| GND | J1 G, J4.2, RV1.1, U7.4 (GND), R3, R4, U6.1 (1OE), U6.4 (2OE), U6.7 (GND), U6.10 (3OE), U1.4 (GND), U1.9 (GND), U2.4 (GND), U2.9 (GND), C1−, C2, C3−, C4, C5, C6−, C7− |
| 3V3 | J1 3V, RV1.3, U7.1 (VCC), R5 |
| POT | J1 A0, RV1.2 (wiper) |
| GPS_TX | U7.3 (TX), J1 D2 |
| GPS_RX | J1 D1, U7.2 (RX) |
| DIN_3V3 | J1 D7, U6.5 (2A), R4 |
| CLK_3V3 | J1 D5, U6.9 (3A), R3 |
| LOAD_3V3 | J1 D6, U6.2 (1A), R5 |
| DIN_U6 | U6.6 (2Y), R7.1 |
| CLK_U6 | U6.8 (3Y), R8.1 |
| LOAD_U6 | U6.3 (1Y), R6.1 |
| DIN | R7.2, U1.1 (DIN) |
| CLK | R8.2, U1.13 (CLK), U2.13 (CLK) |
| LOAD | R6.2, U1.12 (LOAD), U2.12 (LOAD) |
| U2_DIN | U1.24 (DOUT), U2.1 (DIN) |
| U1_ISET | U1.18 (ISET), R1 |
| U2_ISET | U2.18 (ISET), R2 |
| U1_SEG_A | U1.14 (SEG A), U3.11 (a), U4.11 (a) |
| U1_SEG_B | U1.16 (SEG B), U3.7 (b), U4.7 (b) |
| U1_SEG_C | U1.20 (SEG C), U3.4 (c), U4.4 (c) |
| U1_SEG_D | U1.23 (SEG D), U3.2 (d), U4.2 (d) |
| U1_SEG_DP | U1.22 (SEG DP), U3.3 (DP), U4.3 (DP) |
| U1_SEG_E | U1.21 (SEG E), U3.1 (e), U4.1 (e) |
| U1_SEG_F | U1.15 (SEG F), U3.10 (f), U4.10 (f) |
| U1_SEG_G | U1.17 (SEG G), U3.5 (g), U4.5 (g) |
| U2_SEG_A | U2.14 (SEG A), U5.10 (a) |
| U2_SEG_B | U2.16 (SEG B), U5.9 (b) |
| U2_SEG_C | U2.20 (SEG C), U5.1 (c) |
| U2_SEG_D | U2.23 (SEG D), U5.4 (d) |
| U2_SEG_DP | U2.22 (SEG DP), U5.2 (DP) |
| U2_SEG_E | U2.21 (SEG E), U5.3 (e) |
| U2_SEG_F | U2.15 (SEG F), U5.6 (f) |
| U2_SEG_G | U2.17 (SEG G), U5.5 (g) |
| U1_DIG0 | U1.2 (DIG0), U4.6 (CC4) |
| U1_DIG1 | U1.11 (DIG1), U4.8 (CC3) |
| U1_DIG2 | U1.6 (DIG2), U4.9 (CC2) |
| U1_DIG3 | U1.7 (DIG3), U4.12 (CC1) |
| U1_DIG4 | U1.3 (DIG4), U3.6 (CC4) |
| U1_DIG5 | U1.10 (DIG5), U3.8 (CC3) |
| U1_DIG6 | U1.5 (DIG6), U3.9 (CC2) |
| U1_DIG7 | U1.8 (DIG7), U3.12 (CC1) |
| U2_DIG0 | U2.2 (DIG0), U5.7 (CC2) |
| U2_DIG1 | U2.11 (DIG1), U5.8 (CC1) |

Unconnected: U2 pins 3, 5, 6, 7, 8, 10 (unused digit lines) and 24 (DOUT), and U6 pin 11 (4Y).

## Power

Power the clock in either of two ways, or both at once:
- **USB:** a 5 V USB charger (1 A or more) in the NodeMCU's micro-USB socket. A computer's 500 mA port also works for normal use.
- **J4:** any regulated 5 V supply, 1 A or more. Pin 1 is +5V and pin 2 is GND. **5 V only:** J4 feeds the MAX7219s and U6 directly, and a 9–12 V adapter would destroy them.

How the two inputs share the load:
- D1 (from J4) and D2 (from VU) are Schottky diodes into the 5 V rail. Whichever supply is higher carries the load, and neither can feed the other. An external supply can't push current back into a computer's USB port.
- J4 also feeds the NodeMCU's VIN pin, so the NodeMCU runs on J4 alone. On this LoLin board VIN is a separate input with its own diode, so it can't feed back into USB either.
- **Mind J4's polarity.** D1 keeps a reversed J4 hookup off the 5 V rail, but J4 pin 1 goes straight to the NodeMCU's VIN pin. That is only safe if the NodeMCU has its own diode on VIN. Forum reports say this board does, but it hasn't been measured; the check below shows it.
- The rail sits one diode drop below the supply: about 0.3 V at light load, closer to 0.4 V at full brightness. On USB, the cable drops another 0.1–0.3 V, so expect 4.3–4.7 V. That is within the MAX7219's 4.0–5.5 V, but the low end is below the 74AHCT125's specified 4.5 V minimum. A 5.0–5.25 V supply on J4 with short, thick wires keeps more margin, so prefer J4 for a clock that runs all the time.
- **C6, 470 µF on the rail.** Each MAX7219 scans its digits thousands of times a second, and its current jumps by up to about 240 mA as it moves from one digit to the next. C1 and C3 (10 µF each) are too small to cover those steps, so without C6 they come straight through D2 and the USB cable, the same cable that feeds the NodeMCU's 3.3 V regulator. C6 covers most of them. A rough simulation, not a measurement, with a 0.25 Ω cable at intensity 7 puts the swing in the cable current at about 270 mA peak to peak without C6 and 100 mA with it, and the ripple at the NodeMCU's USB input at 65 and 25 mV. C6 doesn't change the average drop across the cable and D2; only a better cable or J4 helps there. Use a low-ESR type: ordinary electrolytics have enough internal resistance to pass a good part of each step on.
- **C7, 220 µF on the display board.** The MAX7219s sit at the far end of the Dupont cable, whose two 5 V and two ground wires add roughly 0.05 Ω each way. C7 covers the current steps there, so the cable carries a steadier current and C6 sees less of each step. The cable drops a few tens of mV more on average.
- Brightness doesn't change, because the MAX7219 sets the segment current itself.

The NodeMCU's own regulator makes 3.3 V for the ESP8266, the pot and the GPS module.

Estimated draw from the 5 V supply:

| Intensity | Typical number shown | Worst case (all segments, WiFi transmitting) |
|---|---|---|
| 15 (full) | ≈ 270 mA | ≈ 500 mA |
| 7 | ≈ 190 mA | ≈ 360 mA |

A computer's 500 mA USB port therefore also works. The optional GPS module adds about 50 mA, which takes the worst case at full brightness to about 550 mA. With the module fitted, use a 1 A charger.

**Check VIN before connecting both supplies at once.** With only USB plugged in, VIN should read well below 5 V against G; forum reports for this board give about 2 V. If it reads the same as VU, your board ties VIN straight to USB, and J4 and USB must not be connected at the same time.

## Brightness

RV1 sets the brightness. Turn it clockwise for brighter. The firmware reads it on A0 and sets the MAX7219s' intensity register; see [Brightness](sketches/epoch-clock/README.md#brightness) in the firmware's README for how.

**Which pot.** Use the B100K. B means a linear taper, 100K is 100 kΩ. Any linear pot from 10 kΩ to 100 kΩ works equally well.

The others would work too, but the knob would feel lopsided. On the NodeMCU, A0 goes through a 220 kΩ and 100 kΩ divider to the ESP8266's 0–1 V input, so A0 has about 320 kΩ to GND. That load pulls the wiper voltage down, more so the higher the pot's value. At half travel:

| Pot | Marking | Reads at half travel (should be 50%) |
|---|---|---|
| 100 kΩ linear | B100K | 46% |
| 1 MΩ linear | B105 | 28% |
| 1 MΩ | 105 | 28% |
| 2 MΩ | 205 | 20% |

On those, the last digit of the code is the number of zeros: 105 is 10 followed by five zeros, 1 MΩ. A high-value pot also lets the ADC pick up more noise. Plain 105 and 205 parts are usually small screwdriver trimmers, which suit a setting you make once rather than a knob.

**Which way.** Look at the pot from the front, shaft toward you, legs down. Pin 1 is the left leg, pin 2 the middle (wiper) and pin 3 the right one. Clockwise moves the wiper toward pin 3, which goes to 3.3 V. If it works backwards, swap the wires on pins 1 and 3.

## GPS

U7 is an optional GY-GPS6MV2 GPS module (u-blox NEO-6M), as a time source alongside NTP. The clock firmware doesn't use it yet. [`sketches/gps-test/`](sketches/gps-test/) checks that a module gets usable time.

- **3.3 V.** The module has its own regulator and also takes 5 V, but on the NodeMCU's 3.3 V its TX can never exceed 3.3 V, which is the most the ESP8266's pins should see. So it needs no level shifting. It draws about 50 mA, well within the NodeMCU's 3.3 V regulator.
- **Serial.** Its TX goes to D2 and its RX to D1, for a software serial port at 9600 baud. The firmware only needs RX to configure the module, for example to ask it whether it knows the current leap-second count.
- **Without the module,** the clock runs on NTP alone. The software serial port turns on D2's internal pull-up, so the empty line stays idle.
- **On the main board** it plugs straight into J6 and hangs off the board's right edge, or hangs on four wires from J6; see [GPS module](tscircuit/README.md#gps-module).
- **Antenna.** Click the patch antenna onto the module's small round connector. The ceramic face goes up, toward the sky. Outdoors works best, a windowsill sometimes, deeper indoors rarely.
- **In the clock's box,** the top, bottom and sides are metal, which GPS signals don't pass through, and the display board fills the front. Tape the patch to the inside of the plastic back panel instead, ceramic face against it, about 2 cm from the metal edges and away from the NodeMCU's end. Facing backwards, it sees only the sky behind the clock, so face the clock's back toward a window. If that isn't enough, an active GPS antenna on a cable, through the back panel, can sit on the windowsill.

## Bring-up

1. With nothing wired, plug in USB, [flash the firmware](sketches/README.md) and open the serial monitor. Expect `WiFi: connected` and then a `time:` line.
2. Measure against G with only USB plugged in: VU about 5 V, and VIN well below 5 V (see [Power](#power)).
3. Unpowered, measure from A0 to G: about 320 kΩ, which is the NodeMCU's divider (see [Brightness](#brightness)).
4. Wire everything per [`wiring.svg`](wiring.svg), or plug the NodeMCU into the [assembled boards](tscircuit/README.md#assembly), and plug in USB. All ten digits should show dashes at once, even before WiFi connects. The Unix time replaces them within a few seconds of the first sync.
5. Turn RV1 end to end. The brightness should step from dim to full, and the monitor logs each `brightness:` change.
6. With RV1 at full brightness, measure the 5 V rail on the main board from U6 pin 14 to pin 7. At least 4.5 V keeps U6 within its rating. If it reads lower on USB, try a shorter USB cable or a supply on J4 (see [Power](#power)). On the display board, U1 pin 19 to pin 4 should read no more than about 0.1 V lower; more points to a poor contact in the cable's 5 V or ground wires.
7. Optional: to check the GPS module, flash [`sketches/gps-test/`](sketches/gps-test/) in place of the clock firmware for a while.

To check the display circuit without the NodeMCU, [`sketches/display-test/`](sketches/display-test/) drives it from an Arduino Nano.

If something is wrong:

| Symptom | Check |
|---|---|
| Nothing lights | About 4.7 V at U1 and U2 pin 19 and at U6 pin 14; if U6 has it and the MAX7219s don't, check the cable's 5 V and GND wires. Check that D1 and D2 have their bands toward the rail. U6 pins 1, 4 and 10 must be at GND. Check the LOAD path: D6 → U6 pin 2, then U6 pin 3 → pin 12 of both MAX7219s. |
| Eight digits work, U5 stays dark | U1 pin 24 → U2 pin 1, and U2 pins 12 and 13 |
| Random segments or flicker | DIN and CLK swapped (the cable plugged on back to front swaps them), or a loose CLK wire |
| Wrong segments in one display | Its pinout: recheck it in diode mode |
| Dashes forever | The serial monitor shows whether WiFi connects. The ESP8266 only joins 2.4 GHz networks. |
| Always dimmest, knob does nothing | The wiper (middle pin) must go to A0, and pin 3 to 3V. A0 should swing from 0 to 3.3 V as you turn. |
| Full brightness after a third of the knob's travel | Your board has no divider on A0: step 4 reads open or many MΩ. Add one: 220 kΩ from the wiper to A0, and 100 kΩ from A0 to G. |
| Knob works backwards | Swap the wires on pot pins 1 and 3. |
