# Epoch Clock · NodeMCU build

This variant of the Epoch Clock replaces the Mega+WiFi R3 with a NodeMCU (ESP8266). One chip joins WiFi, syncs over NTP and drives the displays, so this build has no ATmega2560, no Serial3 link and no DIP switches. Everything from the MAX7219 inputs onward is the same as the main build in `../kicad/` and `../wiring.svg`.

| File | Contents |
|---|---|
| `wiring.svg` | Every pin connection, including R1–R2, C1–C5, D1–D2, the brightness pot RV1, the GPS module U7 and the 74AHCT125 |
| `NodeMCU.ino` | The firmware. It needs only the ESP8266 core, no extra libraries. |
| `secrets.example.h` | Template for the WiFi credentials |
| `gps-test/` | A test sketch that reads the time from a GY-GPS6MV2 GPS module (see `gps-test/README.md`) |
| `pcb/` | Main board and display board for JLCPCB: KiCad projects, Gerber zips, parts list and order settings (see `pcb/README.md`) |
| `tools/` | The scripts that generate `wiring.svg` and both boards from the KiCad schematic. `tools/build_pcb.sh` reruns them all. |

Status: not yet built or run on hardware.

## What changes from the Mega build

| | Mega build | NodeMCU build |
|---|---|---|
| Controller (J1) | Mega+WiFi R3 | NodeMCU, ESP-12E module, CH340 |
| Signal pins | D12 DIN, D11 CLK, D10 LOAD at 5 V | D7 DIN, D5 CLK, D6 LOAD at 3.3 V, through U6 |
| Level shifter | None | U6 74AHCT125 and C5 100 nF |
| Power | 9–12 V barrel adapter into the Mega | 5 V USB charger into the NodeMCU, or any 5 V supply on J4, or both |
| Firmware | One sketch for the ESP8266, one for the ATmega2560 | One sketch |

**Why U6 is needed.** A MAX7219 running on 5 V needs at least 3.5 V to read a logic high. The ESP8266 outputs 3.3 V. Wired directly, it often works anyway, but it's below spec, and failures show up as random segments. The 74AHCT125 runs on 5 V and reads anything above 2 V as high, so it turns the 3.3 V signals into clean 5 V ones. A 74HCT125 has the same pinout and input threshold and works too.

## The board

The board is NodeMCU-style, with an ESP-12E module and a CH340C USB-serial chip, in the wide "LoLin V3" layout. That layout has VU (USB 5 V) and G next to A0, where Amica-style boards have RSV pins instead. The diagram draws it from the component side with USB at the top, using the silkscreen labels. The board is about 31 mm wide, which covers both halves of a standard breadboard, so use two breadboards side by side or jumper wires to its pins.

## Parts

Everything from the main build (U1–U5, R1–R2, C1–C4), plus:

| Ref | Part | Notes |
|---|---|---|
| J1 | NodeMCU, ESP-12E | Replaces the Mega+WiFi R3 |
| U6 | 74AHCT125, DIP-14 (for example SN74AHCT125N) | A 74HCT125 also works |
| C5 | 100 nF ceramic | Across U6 pins 14 and 7, right at the chip |
| D1, D2 | 1N5817 Schottky diode | Join the two 5 V inputs; see Power |
| J4 | 2-pin header, 2.54 mm | Second 5 V input |
| RV1 | Potentiometer, 100 kΩ linear (marked B100K) | Brightness; see Brightness |
| U7 | GY-GPS6MV2 GPS module (u-blox NEO-6M) with its patch antenna | Optional; see GPS |
| | 5 V USB charger, 1 A or more, and a micro-USB cable, or any 5 V supply on J4 | Replaces the barrel adapter |

## Wiring

`wiring.svg` shows every connection. The dashed lines carry 3.3 V logic: the signals before U6, and the GPS module's. These tables cover the new part of the circuit.

**NodeMCU to U6 and the supply rails**

| NodeMCU pin | GPIO | Goes to | Signal |
|---|---|---|---|
| D7 | 13 | U6 pin 5 (2A) | DIN |
| D5 | 14 | U6 pin 9 (3A) | CLK |
| D6 | 12 | U6 pin 2 (1A) | LOAD |
| VU | | D2 anode; D2's cathode feeds the 5 V rail | USB 5 V |
| VIN | | J4 pin 1 | 5 V from J4 |
| G | | GND rail | GND |
| 3V | | RV1 pin 3, U7 VCC | 3.3 V for the pot and the GPS module |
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

On the main board, J6 makes these four connections; see GPS.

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
| 6 (2Y) | U1 pin 1 | DIN |
| 8 (3Y) | U1 pin 13, U2 pin 13 | CLK |
| 3 (1Y) | U1 pin 12, U2 pin 12 | LOAD |
| 14 (VCC) | 5 V | Supply |
| 7 (GND) | GND | Supply |
| 1, 4, 10 (1OE, 2OE, 3OE) | GND | Active-low enables: channels 1–3 on |
| 13 (4OE), 12 (4A) | 5 V | Channel 4 unused: output off, input tied high |
| 11 (4Y) | Nothing | |

The channels look shuffled (DIN on channel 2, LOAD on channel 1) because this assignment keeps the drawn wires from crossing. Any channel works electrically.

U1 DOUT (pin 24) still feeds U2 DIN (pin 1) directly. Nothing goes from the 5 V side back to the ESP8266 (U2's DOUT is unconnected), so none of its pins ever see 5 V.

**Pin choice.**
- D7, D5 and D6 have no role during boot.
- D2 and D1 carry the GPS module's serial link. They also have no role during boot, and they have interrupts, which the software serial port needs. That leaves D0 as the only free pin, and it has no interrupt.
- D3 (GPIO0), D4 (GPIO2) and D8 (GPIO15) set the boot mode, TX and RX carry the USB serial link, and SK, SD, SC and S1–S3 are wired to the flash chip.
- D7 and D5 are the hardware-SPI MOSI and SCK pins, so a hardware-SPI driver could replace the bit-banged one later. LOAD would then have to move off D6, which is MISO, for example to D0.

### Complete connection list

Display pin names follow the datasheets, which are still unverified (see `../CONTEXT.md`). C1 and C3 are polarised.

| Net | Connects |
|---|---|
| +5V | D1 cathode, D2 cathode, U6.12 (4A), U6.13 (4OE), U6.14 (VCC), U1.19 (V+), U2.19 (V+), R1, R2, C1+, C2, C3+, C4, C5 |
| USB_5V | J1 VU, D2 anode |
| EXT_5V | J4.1 (+5V), D1 anode, J1 VIN |
| GND | J1 G, J4.2, RV1.1, U7.4 (GND), U6.1 (1OE), U6.4 (2OE), U6.7 (GND), U6.10 (3OE), U1.4 (GND), U1.9 (GND), U2.4 (GND), U2.9 (GND), C1−, C2, C3−, C4, C5 |
| 3V3 | J1 3V, RV1.3, U7.1 (VCC) |
| POT | J1 A0, RV1.2 (wiper) |
| GPS_TX | U7.3 (TX), J1 D2 |
| GPS_RX | J1 D1, U7.2 (RX) |
| DIN_3V3 | J1 D7, U6.5 (2A) |
| CLK_3V3 | J1 D5, U6.9 (3A) |
| LOAD_3V3 | J1 D6, U6.2 (1A) |
| DIN | U6.6 (2Y), U1.1 (DIN) |
| CLK | U6.8 (3Y), U1.13 (CLK), U2.13 (CLK) |
| LOAD | U6.3 (1Y), U1.12 (LOAD), U2.12 (LOAD) |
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
- D1 (from J4) and D2 (from VU) are Schottky diodes into the 5 V rail. Whichever supply is higher carries the load, and neither can feed the other. An external supply can't push current back into a computer's USB port, and a reversed J4 hookup is blocked.
- J4 also feeds the NodeMCU's VIN pin, so the NodeMCU runs on J4 alone. On this LoLin board VIN is a separate input with its own diode, so it can't feed back into USB either.
- The rail sits one diode drop, about 0.3 V, below the supply: around 4.7 V. That is within the MAX7219's 4.0–5.5 V and the 74AHCT125's 4.5–5.5 V. A supply of 5.0–5.25 V keeps some margin.
- Brightness doesn't change, because the MAX7219 sets the segment current itself.

The NodeMCU's own regulator makes 3.3 V for the ESP8266, the pot and the GPS module.

The 5 V draw is the main build's power budget minus the ATmega2560 and its CH340G, plus about 10 mA for this board's CH340:

| Intensity | Typical reading | Worst case (all segments, WiFi transmitting) |
|---|---|---|
| 15 (full) | ≈ 270 mA | ≈ 500 mA |
| 7 | ≈ 190 mA | ≈ 360 mA |

A computer's 500 mA USB port therefore also works. The optional GPS module adds about 50 mA, which takes the worst case at full brightness to about 550 mA. With the module fitted, use a 1 A charger.

**Check VIN before connecting both supplies at once.** With only USB plugged in, VIN should read well below 5 V against G; forum reports for this board give about 2 V. If it reads the same as VU, your board ties VIN straight to USB, and J4 and USB must not be connected at the same time.

## Brightness

RV1 sets the brightness. Turn it clockwise for brighter. The firmware reads it on A0 and sets the MAX7219s' intensity register, so one knob dims all ten digits evenly, in 16 steps from 1/32 to 31/32 on-time.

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

**How the firmware uses it.**
- **Smoothing:** it reads A0 ten times a second and averages the readings, because the ESP8266's ADC is noisy, especially while WiFi transmits.
- **Square law:** each level adds the same LED on-time. The eye sees big steps at the dim end and small ones at the bright end, so the dim levels get more of the knob's travel.
- **Hysteresis:** a level changes only once the knob is a third of a level past the boundary, so noise can't make the display flicker between two levels.
- **Logging:** the serial monitor prints `brightness: N` on every change.

Without a pot, A0 reads 0 and the display runs at its dimmest. To build without one, set `USE_POT` to `false`, and `INTENSITY` (0–15) then sets a fixed brightness.

## GPS

U7 is an optional GY-GPS6MV2 GPS module (u-blox NEO-6M), as a time source alongside NTP. The clock firmware doesn't use it yet. `gps-test/` is a separate sketch that checks a module gets usable time, and its README covers wiring, the antenna and how to read the results.

- It runs on the NodeMCU's 3.3 V, so its TX never goes above 3.3 V and needs no level shifting.
- Its TX goes to D2 and its RX to D1, for a software serial port at 9600 baud. The firmware only needs RX to configure the module, for example to ask it whether it knows the current leap-second count.
- Without the module the clock works as before. The software serial port turns on D2's internal pull-up, so the empty line stays idle.
- On the main board it plugs straight into J6, or hangs on four wires from J6. See GPS module in `pcb/README.md`.

## Firmware

`NodeMCU.ino` drives the MAX7219s by bit-banging. It uses the same frame and chain logic as `../display-test/display-test.c`, so the two can be compared.
- At power-up it shows ten dashes, which also confirms that both chips and every digit work.
- Once NTP syncs, it shows Unix time. The ESP8266 then keeps time on its own and resyncs every hour.
- It re-sends the MAX7219 configuration every second, so a glitch can't leave a chip in display-test or shutdown mode for long.
- It sets the brightness from RV1 (see Brightness).
- The serial monitor (115200 baud) logs WiFi connects and disconnects, brightness changes, then the Unix time at the first sync and once a minute.

The pin numbers, `USE_POT` and the fixed brightness `INTENSITY` are constants at the top of the sketch.

Install `arduino-cli` and the ESP8266 core. On an Apple Silicon Mac the core's compiler is an Intel binary, so either install Rosetta or compile in the ARM64 Linux container from `Dockerfile`, as `gps-test/Makefile` does. Then, from this directory:

```sh
cp secrets.example.h secrets.h   # then set WIFI_SSID and WIFI_PASS (2.4 GHz network)
PORT=$(ls /dev/cu.usbserial-* | head -1)
arduino-cli compile --fqbn esp8266:esp8266:nodemcuv2 .
arduino-cli upload  --fqbn esp8266:esp8266:nodemcuv2 -p "$PORT" .
arduino-cli monitor -p "$PORT" -c baudrate=115200
```

The display can stay connected while uploading, because flashing doesn't use D5–D7. The digits may show garbage during the upload and clear when the sketch starts.

## Bring-up

1. Check each display's pinout with a multimeter in diode mode. The pinouts come from datasheets and haven't been measured.
2. With nothing wired, plug in USB, upload the sketch and open the monitor. Expect `WiFi: connected` and then a `time:` line.
3. Measure against G with only USB plugged in: VU about 5 V, and VIN well below 5 V (see Power).
4. Unpowered, measure from A0 to G: about 320 kΩ, which is the NodeMCU's divider (see Brightness).
5. Wire everything per `wiring.svg` and plug in USB. All ten digits should show dashes at once, even before WiFi connects. The Unix time replaces them within a few seconds of the first sync.
6. Turn RV1 end to end. The brightness should step from dim to full, and the monitor logs each `brightness:` change.
7. Optional: to check the GPS module, flash `gps-test/` in place of the clock firmware for a while; see `gps-test/README.md`.

If something is wrong:

| Symptom | Check |
|---|---|
| Nothing lights | About 4.7 V at U1 and U2 pin 19 and at U6 pin 14. Check that D1 and D2 have their bands toward the rail. U6 pins 1, 4 and 10 must be at GND. Check the LOAD path: D6 → U6 pin 2, then U6 pin 3 → pin 12 of both MAX7219s. |
| Eight digits work, U5 stays dark | U1 pin 24 → U2 pin 1, and U2 pins 12 and 13 |
| Random segments or flicker | DIN and CLK swapped, or a loose CLK wire |
| Wrong segments in one display | Its pinout: recheck it in diode mode |
| Dashes forever | The serial monitor shows whether WiFi connects. The ESP8266 only joins 2.4 GHz networks. |
| Always dimmest, knob does nothing | The wiper (middle pin) must go to A0, and pin 3 to 3V. A0 should swing from 0 to 3.3 V as you turn. |
| Full brightness after a third of the knob's travel | Your board has no divider on A0: step 4 reads open or many MΩ. Add one: 220 kΩ from the wiper to A0, and 100 kΩ from A0 to G. |
| Knob works backwards | Swap the wires on pot pins 1 and 3. |

## How the diagram was made

`tools/wiring_nodemcu.py` generated `wiring.svg` from the netlist of `../kicad/epoch-clock.kicad_sch`, with J1 swapped for the NodeMCU, U6 and C5 added, the second 5 V input (J4, D1, D2) added, the brightness pot RV1 added, and the GPS module U7 added. `tools/netlist.py` reads the netlist, and `tools/derive_nodemcu.py` makes the swap. Before writing the file, the script works out the connections again from the drawn wires alone and checks that they equal that netlist. It also checks that no wire touches another net or passes through a part, and that the pin labels on U1–U5 match the schematic's pin names. This variant has no KiCad schematic of its own. The circuit boards in `pcb/` are generated from the same netlist.
