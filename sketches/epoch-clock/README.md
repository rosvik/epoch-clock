# Clock firmware

`epoch-clock.ino` runs the clock on the NodeMCU. Build and flash it as described in [Building the NodeMCU sketches](../README.md#building-the-nodemcu-sketches). It needs `secrets.h` for the WiFi credentials.

- At power-up it shows ten dashes, which also confirms that both chips and every digit work.
- Once NTP syncs, it shows Unix time. The ESP8266 then keeps time on its own and resyncs every hour.
- It re-sends the MAX7219 configuration every second, so a glitch can't leave a chip in display-test or shutdown mode for long.
- It sets the brightness from the pot; see [Brightness](#brightness).
- The serial monitor (115200 baud) logs WiFi connects and disconnects, brightness changes, then the Unix time at the first sync and once a minute.

It drives the MAX7219s by bit-banging. It uses the same frame and chain logic as [`display-test.c`](../display-test/display-test.c), so the two can be compared. The pin numbers, `USE_POT` and the fixed brightness `INTENSITY` are constants at the top of the sketch. The pins are explained in [Wiring](../../README.md#wiring).

The display can stay connected while uploading, because flashing doesn't use D5–D7. The digits may show garbage during the upload and clear when the sketch starts.

## Brightness

The firmware reads the pot on A0 and sets the MAX7219s' intensity register, so one knob dims all ten digits evenly, in 16 steps from 1/32 to 31/32 on-time. Which pot to use and how to wire it is in [Brightness](../../README.md#brightness).

- **Smoothing:** it reads A0 ten times a second and averages the readings, because the ESP8266's ADC is noisy, especially while WiFi transmits.
- **Square law:** each level adds the same LED on-time. The eye sees big steps at the dim end and small ones at the bright end, so the dim levels get more of the knob's travel.
- **Hysteresis:** a level changes only once the knob is a third of a level past the boundary, so noise can't make the display flicker between two levels.
- **Logging:** the serial monitor prints `brightness: N` on every change.

Without a pot, A0 reads 0 and the display runs at its dimmest. To build without one, set `USE_POT` to `false`, and `INTENSITY` (0–15) then sets a fixed brightness.
