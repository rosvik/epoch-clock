# Build environment for the NodeMCU sketches: arduino-cli and the ESP8266 core
# on ARM64 Linux. The core's macOS compiler is an Intel binary that needs
# Rosetta on Apple Silicon, but its Linux ARM64 compiler runs natively in
# OrbStack or Docker. gps-test/Makefile builds the image and uses it.
FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl python3 \
 && rm -rf /var/lib/apt/lists/*

ARG CLI_VERSION=1.5.1
ARG CLI_SHA256=1e69e077479f300614d4551334e0a33f08ee40b04315d83b8e7e0e94f0d0ee62
RUN curl -fsSL -o /tmp/cli.tgz \
      https://github.com/arduino/arduino-cli/releases/download/v${CLI_VERSION}/arduino-cli_${CLI_VERSION}_Linux_ARM64.tar.gz \
 && echo "${CLI_SHA256}  /tmp/cli.tgz" | sha256sum -c - \
 && tar -xzf /tmp/cli.tgz -C /usr/local/bin arduino-cli \
 && rm /tmp/cli.tgz

ARG CORE_VERSION=3.1.2
RUN arduino-cli config init \
 && arduino-cli config add board_manager.additional_urls \
      https://arduino.esp8266.com/stable/package_esp8266com_index.json \
 && arduino-cli core update-index \
 && arduino-cli core install esp8266:esp8266@${CORE_VERSION}
