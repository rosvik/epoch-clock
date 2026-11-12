# GPS test

Checks whether a GY-GPS6MV2 (u-blox NEO-6M) gives the NodeMCU usable time. The sketch reads the GPS's NMEA output and reports the receiver's state, the time it gets and, when it can reach NTP, how far the GPS time is from NTP. It needs nothing from the display circuit.

| File | Contents |
|---|---|
| `gps-test.ino` | The sketch. It needs only the ESP8266 core, no extra libraries. |
| `nmea.h` | NMEA parser, plain C++ so it can be tested on a computer |

## Wiring

Unplug USB before wiring. D1 and D2 below are NodeMCU pins, not the clock's diodes D1 and D2.

| GPS pin | NodeMCU pin | Notes |
|---|---|---|
| VCC | 3V | Any of the three |
| GND | G | |
| TX | D2 (GPIO4) | GPS data into the NodeMCU |
| RX | D1 (GPIO5) | Optional: the test only listens. Needed later only to configure the GPS. |

On the clock's main board, the module plugs straight into J6, which makes the same four connections. See GPS module in `../pcb/README.md`.

- **Why 3V.** The module has its own regulator and also takes 5 V. On 3V its TX can never exceed 3.3 V, which is the most the ESP8266's pins should see. It draws about 50 mA, well within the NodeMCU's 3.3 V regulator.
- **Why D1 and D2.** D5–D7 drive the display and A0 reads the pot, so D1 and D2 stay free when the GPS joins the clock. D3, D4 and D8 set the boot mode at power-up, and the GPS's TX idles high, which on D8 would stop the board from booting. D0 has no interrupt, which the software serial port needs.
- **Antenna.** Click the patch antenna onto the module's small round connector. The ceramic face goes up, toward the sky. Outdoors works best, a windowsill sometimes, deeper indoors rarely.

## Build and upload

`make flash` compiles the sketch in an ARM64 Linux container and flashes it from the Mac. The ESP8266 core's macOS compiler is an Intel binary that needs Rosetta on Apple Silicon. Its Linux ARM64 compiler runs natively in the container. You need:
- OrbStack, or Docker Desktop, running. The first `make` builds the `epoch-clock-esp8266` image from `../Dockerfile`, which takes a minute or two.
- esptool for flashing: `brew install esptool`
- arduino-cli for `make monitor`: `brew install arduino-cli`

```sh
make            # compile into build/
make flash      # compile, then write to the NodeMCU on /dev/cu.usbserial-*
make monitor    # serial log at 115200 baud; quit with Ctrl-C
```

The build picks up the WiFi credentials from `../secrets.h`, the same file the clock sketch uses. Without it, the board runs only its own network and skips NTP. Override the port with `make flash PORT=/dev/cu.usbserial-XXXX`, and slow the upload with `BAUD=115200` if it fails.

## Following it away from the computer

Power the NodeMCU from any USB charger or power bank. There are three ways to see what it's doing.

**LEDs.** The NodeMCU's blue LED (on the metal-shielded module):

| Blue LED | Meaning |
|---|---|
| Off | No valid data from the GPS: check the wiring |
| A short flash each second | The GPS is talking but has no fix yet |
| Lit, with a short gap each second | GPS time with a fix |

The GPS module's own LED blinks once a second once it has a fix.

**From a phone.** The board always runs its own WiFi network. Join `epoch-gps` with password `epochclock` and open http://192.168.4.1/. Some phones warn that the network has no internet and switch back to mobile data; choose to stay connected. To change the name or password, define `AP_SSID` and `AP_PASS` in `secrets.h`.

**From the Mac.** With `secrets.h` in place, the board also joins your network. Open http://epoch-gps.local/, or run `curl -4 epoch-gps.local/log` for the log as plain text. The `-4` matters: without it, macOS first asks for an IPv6 address, which the ESP8266 doesn't answer, and each request waits 5 s. The board's address is also in the log. If the network isn't found within 30 s of power-up, the board stops looking and keeps only its own network, because searching disturbs phones connected to it.

The page refreshes every 2 s. It shows the status, the log (newest first) and the last sentences from the GPS. A summary line goes to the log every 15 s, and a time line once a minute while there is a fix.

## Reading the results

| Log says | Meaning |
|---|---|
| `no data` | Nothing arrives on D2. Check GPS TX → D2, and power. |
| `bytes but no valid sentence` | A bad wire, or the GPS runs at another baud rate than 9600 |
| `bad sentence` now and then | A loose or long wire, or the board was busy for a moment. `overflows` above 0 means data was lost while the board was busy. |
| `0 heard` while some are `in view` | The antenna can't see the sky, or isn't connected |
| `4 heard`, best 30 dB-Hz or more | A fix should follow within a minute or so |
| `time ... without a fix` | The time comes from the module's battery-backed clock or a single satellite and may be off |
| `FIX` | Position fix: the time is from the satellites |

**First fix.** From cold, the first fix takes from about 30 s to several minutes under open sky, longer by a window. The module's small backup battery keeps satellite data between power-ups, which makes later starts much faster. It is often flat when new and charges while the module is powered.

**GPS − NTP.** Expect a small negative number, between about −0.1 and −1 s. The GPS sends a time sentence just after the second it names, so this is not an error. A difference of a few whole seconds means the GPS time is off. Right after a cold start that is expected: GPS time runs 18 s ahead of UTC, and until the receiver has received the current leap-second count it uses an older count built into its firmware. The satellites broadcast that count every 12.5 minutes, so the difference should drop to below a second within about 13 minutes of the first fix.
