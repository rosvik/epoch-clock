# Display test

Tests the display circuit without the NodeMCU. An Arduino Nano (ATmega328P, 16 MHz) starts on 1234567890 and adds one to every digit (mod 10) once a second. The Nano's D13 LED toggles on each step, so you can see the program running even if the display wiring is wrong. The serial port (9600 baud) logs each boot and step.

`display-test.c` is plain C for avr-gcc, not an Arduino sketch.

## Wiring

The Nano runs on 5 V, so it drives the MAX7219s directly, without U6:

| Nano pin | Goes to |
|---|---|
| D12 | U1 pin 1 (DIN) |
| D11 | U1 pin 13 and U2 pin 13 (CLK) |
| D10 | U1 pin 12 and U2 pin 12 (LOAD) |
| 5V | 5 V rail |
| GND | GND rail |

Everything from the MAX7219s onward is wired as in [`wiring.svg`](../../wiring.svg). The test also works with only U1 fitted.

## Build and flash

You need avr-gcc (Homebrew tap `osx-cross/avr`) and avrdude.

```sh
make          # compile display-test.hex
make flash    # compile, then write to the Nano on /dev/cu.usbserial-*
```

The Makefile expects a Nano with the old bootloader, at 57600 baud. For the new bootloader, use `make flash BAUD=115200`. Override the port with `PORT=/dev/cu.usbserial-XXXX`.
