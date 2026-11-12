# Compiles in an ARM64 Linux container (OrbStack or Docker) and flashes from
# the Mac. The ESP8266 core's macOS compiler is an Intel binary that would
# need Rosetta; its Linux ARM64 compiler runs natively in the container.
#
#   make          compile into build/
#   make flash    compile, then write to the NodeMCU (needs: brew install esptool)
#   make monitor  serial monitor at 115200 baud; quit with Ctrl-C
#
# The container sees the whole NodeMCU directory and has it on the include
# path, so ../secrets.h holds the WiFi credentials for this sketch too.

SKETCH := $(notdir $(CURDIR))
IMAGE := epoch-clock-esp8266
FQBN := esp8266:esp8266:nodemcuv2
PORT ?= $(firstword $(wildcard /dev/cu.usbserial-*))
BAUD ?= 460800
BIN := build/$(SKETCH).ino.bin

$(BIN): $(wildcard *.ino *.h ../secrets.h ../Dockerfile)
	docker build -q -t $(IMAGE) - < ../Dockerfile
	docker run --rm -v "$(abspath ..)":/src -v $(IMAGE)-cache:/root/.cache/arduino \
	  -w /src/$(SKETCH) $(IMAGE) arduino-cli compile --fqbn $(FQBN) --warnings all \
	  --build-property compiler.cpp.extra_flags=-I/src --output-dir build .

flash: $(BIN)
	esptool --port $(PORT) --baud $(BAUD) write-flash 0x0 $(BIN)

monitor:
	arduino-cli monitor -p $(PORT) -c baudrate=115200

clean:
	rm -rf build

.PHONY: flash monitor clean
