// Epoch Clock for a NodeMCU (ESP8266): syncs over NTP and shows Unix time on
// ten seven-segment digits through two daisy-chained MAX7219 drivers.
//
// Wiring is in ../../wiring.svg. D7, D5 and D6 drive DIN, CLK and LOAD through a
// 74AHCT125 (U6), which lifts the 3.3 V signals to the 5 V logic level the
// MAX7219 needs. The chain is U6 -> U1 (device 0, places 10^7..10^0 on
// DIG7..DIG0) -> DOUT -> U2 (device 1, places 10^9..10^8 on DIG1..DIG0).
//
// The display shows ten dashes until the first NTP sync. The configuration is
// re-sent every second, so a chip knocked into a bad state (display test,
// shutdown, wrong decode mode) by a glitch recovers on its own.
//
// A potentiometer (RV1) across 3.3 V and GND, wiper on A0, sets the brightness.

#include <ESP8266WiFi.h>
#include <string.h>
#include <time.h>
#include "secrets.h"

const uint8_t PIN_DIN = D7;  // GPIO13, to U6 pin 5
const uint8_t PIN_CLK = D5;  // GPIO14, to U6 pin 9
const uint8_t PIN_LOAD = D6; // GPIO12, to U6 pin 2

const bool USE_POT = true;        // false: no pot fitted, use INTENSITY
const uint8_t INTENSITY = 7;      // 0 (dimmest) to 15

const uint8_t CHIPS = 2;
const uint8_t PLACES = 10;

enum : uint8_t {
  REG_NOOP = 0x00,
  REG_DIGIT0 = 0x01,
  REG_DECODE = 0x09,
  REG_INTENSITY = 0x0A,
  REG_SCAN_LIMIT = 0x0B,
  REG_SHUTDOWN = 0x0C,
  REG_DISPLAY_TEST = 0x0F,
};

const uint8_t CODE_B_DASH = 0x0A;

// About 1 µs per half clock (roughly 400 kHz), far inside the MAX7219's
// 10 MHz limit and forgiving of long breadboard wires.
static void shift16(uint16_t word) {
  for (int8_t bit = 15; bit >= 0; bit--) {
    digitalWrite(PIN_DIN, (word >> bit) & 1);
    delayMicroseconds(1);
    digitalWrite(PIN_CLK, HIGH); // the MAX7219 samples DIN on the rising edge
    delayMicroseconds(1);
    digitalWrite(PIN_CLK, LOW);
  }
}

// The first word clocked out ends up in the chip farthest down the chain, so
// send device CHIPS-1 first and device 0 last. The other chip gets a no-op.
static void write_chip(uint8_t chip, uint8_t reg, uint8_t value) {
  digitalWrite(PIN_LOAD, LOW);
  delayMicroseconds(1);
  for (int8_t i = CHIPS - 1; i >= 0; i--)
    shift16(i == chip ? (uint16_t)(reg << 8 | value) : (uint16_t)(REG_NOOP << 8));
  delayMicroseconds(1);
  digitalWrite(PIN_LOAD, HIGH); // latch
  delayMicroseconds(1);
}

static void write_all(uint8_t reg, uint8_t value) {
  for (uint8_t chip = 0; chip < CHIPS; chip++)
    write_chip(chip, reg, value);
}

static uint8_t intensity = INTENSITY;

// Reads the pot ten times a second and returns true when the level changes.
// - The NodeMCU's own divider on A0 scales 0-3.3 V to the ADC's 0-1 V, giving
//   0-1023. That ADC is noisy, more so while WiFi transmits, so readings are
//   averaged.
// - Square law: each level up adds the same LED on-time, which the eye sees as
//   big steps at the dim end and small ones at the bright end, so the dim levels
//   get more of the knob's travel.
// - Hysteresis: the level changes only once the knob is a third of a level past
//   the boundary, so noise can't make it flicker between two levels.
static bool read_pot() {
  static uint32_t last = 0;
  static float avg = -1;
  if (avg >= 0 && millis() - last < 100)
    return false; // reading A0 much more often can disturb the WiFi
  last = millis();
  int raw = analogRead(A0);
  avg = avg < 0 ? raw : avg + (raw - avg) / 4;
  float x = avg / 1023;
  float pos = x * x * 16; // level n covers [n, n + 1)
  if (pos >= intensity - 0.33f && pos < intensity + 1.33f)
    return false;
  uint8_t level = pos >= 15 ? 15 : (uint8_t)pos;
  if (level == intensity)
    return false;
  intensity = level;
  return true;
}

static void configure() {
  write_all(REG_DISPLAY_TEST, 0);
  write_all(REG_SCAN_LIMIT, 7); // both chips scan 8 digits, so all ten match in brightness
  write_all(REG_DECODE, 0xFF);  // Code B font on every digit
  write_all(REG_INTENSITY, intensity);
  write_all(REG_SHUTDOWN, 1); // normal operation
}

// codes[p] is the Code B value for place 10^p.
static void show(const uint8_t codes[PLACES]) {
  for (uint8_t p = 0; p < PLACES; p++) {
    uint8_t chip = p < 8 ? 0 : 1;
    uint8_t dig = p < 8 ? p : p - 8;
    write_chip(chip, REG_DIGIT0 + dig, codes[p]);
  }
}

static void show_time(time_t t) {
  uint8_t codes[PLACES];
  for (uint8_t p = 0; p < PLACES; p++) {
    codes[p] = t % 10;
    t /= 10;
  }
  show(codes);
}

static void show_dashes() {
  uint8_t codes[PLACES];
  memset(codes, CODE_B_DASH, sizeof codes);
  show(codes);
}

// The clock counts from 1970 until the first NTP sync.
static bool synced(time_t t) { return t > 1700000000; }

void setup() {
  Serial.begin(115200);
  pinMode(PIN_DIN, OUTPUT);
  pinMode(PIN_CLK, OUTPUT);
  pinMode(PIN_LOAD, OUTPUT);
  digitalWrite(PIN_LOAD, HIGH);
  digitalWrite(PIN_CLK, LOW);
  delay(50); // let the MAX7219s power up

  if (USE_POT)
    read_pot(); // so the first frame already has the knob's brightness
  configure();
  show_dashes();

  Serial.println();
  Serial.println("epoch-clock: connecting to " WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTime(0, 0, "pool.ntp.org"); // Unix time is UTC, so no time zone is needed
}

void loop() {
  static time_t shown = 0;
  static bool was_connected = false;
  static bool was_synced = false;

  bool connected = WiFi.status() == WL_CONNECTED;
  if (connected != was_connected) {
    was_connected = connected;
    Serial.println(connected ? "WiFi: connected" : "WiFi: disconnected");
  }

  if (USE_POT && read_pot()) {
    write_all(REG_INTENSITY, intensity);
    Serial.printf("brightness: %u\n", intensity);
  }

  time_t now = time(nullptr);
  if (now != shown) {
    shown = now;
    configure();
    if (synced(now)) {
      show_time(now);
      if (!was_synced || now % 60 == 0)
        Serial.printf("time: %lu\n", (unsigned long)now);
      was_synced = true;
    } else {
      show_dashes();
    }
  }
  delay(10);
}
