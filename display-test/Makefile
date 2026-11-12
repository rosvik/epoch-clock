MCU = atmega328p
F_CPU = 16000000UL
PORT ?= $(firstword $(wildcard /dev/cu.usbserial-*))
# The Nano clone on hand has the old bootloader. Use BAUD=115200 for the new one.
BAUD ?= 57600

display-test.hex: display-test.c
	avr-gcc -mmcu=$(MCU) -DF_CPU=$(F_CPU) -Os -Wall -Wextra -o display-test.elf display-test.c
	avr-objcopy -O ihex -R .eeprom display-test.elf display-test.hex
	avr-size display-test.elf

flash: display-test.hex
	avrdude -c arduino -p m328p -P $(PORT) -b $(BAUD) -U flash:w:display-test.hex:i

clean:
	rm -f display-test.elf display-test.hex

.PHONY: flash clean
