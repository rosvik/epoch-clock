# Sketches

| Sketch | Runs on | What it does |
|---|---|---|
| [`epoch-clock/`](epoch-clock/) | NodeMCU | The clock firmware |
| [`gps-test/`](gps-test/) | NodeMCU | Checks that the GPS module gets usable time |
| [`display-test/`](display-test/) | Arduino Nano | Counts on all ten digits, to test the display circuit without the NodeMCU |

The NodeMCU sketches need only the ESP8266 core, no extra libraries. `display-test` is plain C for avr-gcc and builds on its own; see its README.

## Building the NodeMCU sketches

`epoch-clock` and `gps-test` build the same way, with the shared rules in `esp8266.mk`. From the sketch's directory:

```sh
make            # compile into build/
make flash      # compile, then write to the NodeMCU on /dev/cu.usbserial-*
make monitor    # serial log at 115200 baud; quit with Ctrl-C
```

`make` compiles in an ARM64 Linux container, and `make flash` flashes from the Mac. The ESP8266 core's macOS compiler is an Intel binary that needs Rosetta on Apple Silicon. Its Linux ARM64 compiler runs natively in the container. You need:
- OrbStack, or Docker Desktop, running. The first `make` builds the `epoch-clock-esp8266` image from `Dockerfile`, which takes a minute or two.
- esptool for flashing: `brew install esptool`
- arduino-cli for `make monitor`: `brew install arduino-cli`

Override the port with `make flash PORT=/dev/cu.usbserial-XXXX`, and slow the upload with `BAUD=115200` if it fails.

**WiFi credentials.** Both sketches read them from `secrets.h` in this directory, which git ignores:

```sh
cp secrets.example.h secrets.h   # then set WIFI_SSID and WIFI_PASS
```

The ESP8266 only joins 2.4 GHz networks. The clock needs `secrets.h` to compile; `gps-test` builds without it.

**Without the container.** With Rosetta, or on an Intel Mac or Linux, arduino-cli can compile natively once the ESP8266 core is installed. Pass this directory as an include path so the sketch finds `secrets.h`, then upload with arduino-cli:

```sh
arduino-cli compile --fqbn esp8266:esp8266:nodemcuv2 --build-property "compiler.cpp.extra_flags=-I$PWD/.." .
arduino-cli upload  --fqbn esp8266:esp8266:nodemcuv2 -p /dev/cu.usbserial-XXXX .
```
