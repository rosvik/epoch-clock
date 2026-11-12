// GPS test for the Epoch Clock's NodeMCU: reads the time from a GY-GPS6MV2
// (u-blox NEO-6M) and reports what the receiver is doing, so it can be
// followed while the board sits by a window, away from the computer.
//
// Output goes to the USB serial port (115200 baud) and to a web page. The
// board always runs its own WiFi access point for the page. With WiFi
// credentials in secrets.h it also joins that network, syncs over NTP and
// compares the GPS time with NTP. See README.md for wiring and use.

#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <ESP8266mDNS.h>
#include <SoftwareSerial.h>
#include <stdarg.h>
#include <sys/time.h>
#include <time.h>
#include "nmea.h"

#if __has_include("secrets.h")
#include "secrets.h"
#endif
#ifndef AP_SSID
#define AP_SSID "epoch-gps"
#endif
#ifndef AP_PASS
#define AP_PASS "epochclock" // WPA2 needs at least 8 characters
#endif
#define HOSTNAME "epoch-gps"

const uint8_t PIN_GPS_RX = D2;  // GPIO4, from the GPS module's TX
const uint8_t PIN_GPS_TX = D1;  // GPIO5, to the GPS module's RX (this test only listens)
const uint8_t PIN_LED = D4;     // GPIO2, the blue LED on the ESP-12E module, lit when LOW
const uint32_t GPS_BAUD = 9600; // the NEO-6M's default

// The GPS sends about 500 bytes a second. A 256-byte buffer covers the half
// second or so the loop can be stuck sending a web page.
SoftwareSerial gps;
ESP8266WebServer web(80);

// ---- Log: printed to serial, and the last LOG_LINES kept for the web page.

const uint8_t LOG_LINES = 40;
const uint8_t LOG_WIDTH = 120;
static char log_lines[LOG_LINES][LOG_WIDTH];
static uint8_t log_next, log_count;

static void say(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
static void say(const char *fmt, ...) {
  char *line = log_lines[log_next];
  int n = snprintf(line, LOG_WIDTH, "[%5lus] ", millis() / 1000);
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(line + n, LOG_WIDTH - n, fmt, ap);
  va_end(ap);
  Serial.println(line);
  log_next = (log_next + 1) % LOG_LINES;
  if (log_count < LOG_LINES) log_count++;
}

// i = 0 is the oldest line kept.
static const char *log_line(uint8_t i) {
  return log_lines[(log_next + LOG_LINES - log_count + i) % LOG_LINES];
}

// The last RAW_LINES sentences from the GPS, as received.
const uint8_t RAW_LINES = 12;
static char raw_lines[RAW_LINES][84];
static uint8_t raw_next, raw_count;

// ---- GPS

static Nmea nmea;
static uint32_t gps_bytes, gps_good, gps_bad, gps_overflows;
static uint32_t last_sentence_ms, last_rmc_ms;
static double offset;     // GPS time minus NTP time, in seconds, at the last RMC
static bool have_offset;  // offset is set
static bool ntp_synced;

// The clock counts from 1970 until the first NTP sync.
static bool clock_synced() { return time(nullptr) > 1700000000; }

// "1762953600 (2026-11-12 13:20:00 UTC)"
static const char *gps_time_text() {
  static char s[48];
  snprintf(s, sizeof s, "%lu (%04u-%02u-%02u %02u:%02u:%02u UTC)", (unsigned long)nmea.unix_time,
           nmea.year, nmea.month, nmea.day, nmea.hour, nmea.minute, nmea.second);
  return s;
}

static const char *offset_text() {
  static char s[40];
  if (have_offset)
    snprintf(s, sizeof s, "GPS - NTP = %+.2f s", offset);
  else if (ntp_synced)
    snprintf(s, sizeof s, "NTP synced, waiting for GPS time");
  else
    snprintf(s, sizeof s, "no NTP to compare with");
  return s;
}

// 0: no time yet, 1: time but no fix, 2: time and fix.
static int8_t gps_state() { return !nmea.has_time ? 0 : nmea.fix ? 2 : 1; }

static void on_rmc() {
  static int8_t shown_state = -1;
  last_rmc_ms = millis();
  if (nmea.has_time && ntp_synced) {
    // The GPS sends RMC a little after the second it names, so expect a small
    // negative offset. Whole seconds mean the GPS time is wrong.
    struct timeval tv;
    gettimeofday(&tv, nullptr);
    offset = (double)nmea.unix_time - (tv.tv_sec + tv.tv_usec / 1e6);
    have_offset = true;
  }
  int8_t state = gps_state();
  if (state != shown_state) {
    shown_state = state;
    if (state == 0)
      say("gps: no time yet");
    else if (state == 1)
      say("gps: time %s without a fix, may be off. %s", gps_time_text(), offset_text());
    else
      say("gps: FIX. time %s. %s", gps_time_text(), offset_text());
  } else if (state == 2 && nmea.second == 0) {
    say("gps: time %s. %s", gps_time_text(), offset_text());
  }
}

static void handle_sentence(char *s) {
  char *raw = raw_lines[raw_next];
  size_t i = 0;
  for (; s[i] && i < sizeof raw_lines[0] - 1; i++)
    raw[i] = s[i] >= ' ' && s[i] <= '~' ? s[i] : '?'; // garbage at a wrong baud rate
  raw[i] = 0;
  raw_next = (raw_next + 1) % RAW_LINES;
  if (raw_count < RAW_LINES) raw_count++;

  NmeaKind kind = nmea_parse(s, nmea);
  if (kind == NMEA_BAD) {
    gps_bad++;
    if (gps_bad <= 3 || gps_bad % 100 == 0)
      say("gps: bad sentence #%lu: %s", (unsigned long)gps_bad, raw);
    return;
  }
  if (gps_good++ == 0)
    say("gps: receiving, first sentence: %s", raw);
  last_sentence_ms = millis();
  if (kind == NMEA_TXT)
    say("gps says: %s", nmea.text);
  else if (kind == NMEA_RMC)
    on_rmc();
}

static void poll_gps() {
  static char buf[96]; // NMEA sentences are at most 82 characters
  static uint8_t len;
  if (gps.overflow() && gps_overflows++ < 3)
    say("gps: receive buffer overflowed, data lost");
  while (gps.available()) {
    char c = gps.read();
    gps_bytes++;
    if (c == '$')
      len = 0;
    if (c == '\r' || c == '\n') {
      if (len) {
        buf[len] = 0;
        handle_sentence(buf);
        len = 0;
      }
    } else if (len < sizeof buf - 1) {
      buf[len++] = c;
    }
  }
}

static void summary() {
  if (gps_bytes == 0) {
    say("gps: no data. Check GPS TX -> NodeMCU D2, GND -> G and VCC -> 3V");
  } else if (gps_good == 0) {
    say("gps: %lu bytes but no valid sentence: wrong baud rate or a bad wire",
        (unsigned long)gps_bytes);
  } else {
    static const char *names[] = {"no time", "time, no fix", "FIX"};
    say("gps: %s. %u used, %u in view, %u heard, best %u dB-Hz. %lu bad",
        names[gps_state()], nmea.used, nmea.in_view, nmea.heard, nmea.best_snr,
        (unsigned long)gps_bad);
  }
}

// Off: no sentence from the GPS for 2 s. A short flash each second: the GPS
// talks but has no fix yet. Lit with a short gap each second: GPS time with a fix.
static void update_led() {
  uint32_t since = millis() - last_rmc_ms;
  bool on;
  if (gps_good == 0 || since > 2000)
    on = false;
  else if (gps_state() == 2)
    on = since > 100;
  else
    on = since < 100;
  digitalWrite(PIN_LED, on ? LOW : HIGH);
}

// ---- WiFi and NTP

static void start_wifi() {
  WiFi.persistent(false); // don't write WiFi settings to flash
  WiFi.hostname(HOSTNAME);
#ifdef WIFI_SSID
  WiFi.mode(WIFI_AP_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTime(0, 0, "pool.ntp.org");
  say("wifi: joining %s", WIFI_SSID);
#else
  WiFi.mode(WIFI_AP);
  say("wifi: no secrets.h, so no network to join and no NTP");
#endif
  WiFi.softAP(AP_SSID, AP_PASS);
  say("wifi: access point %s, password %s, page at http://%s/", AP_SSID, AP_PASS,
      WiFi.softAPIP().toString().c_str());
}

static void watch_wifi() {
#ifdef WIFI_SSID
  static bool was_connected, ever_connected, gave_up, mdns;
  bool connected = WiFi.status() == WL_CONNECTED;
  if (connected != was_connected) {
    was_connected = connected;
    if (connected) {
      ever_connected = true;
      say("wifi: joined %s, page at http://%s/ and http://%s.local/", WIFI_SSID,
          WiFi.localIP().toString().c_str(), HOSTNAME);
      if (!mdns && MDNS.begin(HOSTNAME)) {
        MDNS.addService("http", "tcp", 80);
        mdns = true;
      }
    } else {
      say("wifi: lost %s", WIFI_SSID);
    }
  }
  // While it searches for a network, the ESP8266 hops channels, which keeps
  // dropping phones off its access point. Out of range, stop searching.
  if (!ever_connected && !gave_up && millis() > 30000) {
    gave_up = true;
    WiFi.enableSTA(false);
    say("wifi: %s not found, access point only. Reset to try again", WIFI_SSID);
  }
  if (mdns)
    MDNS.update();
  if (!ntp_synced && clock_synced()) {
    ntp_synced = true;
    say("ntp: synced, time %lu", (unsigned long)time(nullptr));
  }
#endif
}

// ---- Web page

static void add_escaped(String &h, const char *s) {
  for (; *s; s++) {
    if (*s == '<') h += F("&lt;");
    else if (*s == '&') h += F("&amp;");
    else h += *s;
  }
}

static void add_status(String &h) {
  char s[160];
  uint32_t now = millis();
  snprintf(s, sizeof s, "GPS data    %lu bytes, %lu sentences, %lu bad, %lu overflows\n",
           (unsigned long)gps_bytes, (unsigned long)gps_good, (unsigned long)gps_bad,
           (unsigned long)gps_overflows);
  h += s;
  if (gps_good)
    snprintf(s, sizeof s, "Last data   %.1f s ago\n", (now - last_sentence_ms) / 1000.0);
  else
    snprintf(s, sizeof s, "Last data   never\n");
  h += s;
  snprintf(s, sizeof s, "Receiver    %s, quality %u, %u satellites used, HDOP %.2f\n",
           nmea.fix ? "FIX" : "no fix", nmea.quality, nmea.used, nmea.hdop);
  h += s;
  snprintf(s, sizeof s, "Satellites  %u in view, %u heard, strongest %u dB-Hz\n",
           nmea.in_view, nmea.heard, nmea.best_snr);
  h += s;
  snprintf(s, sizeof s, "GPS time    %s\n", nmea.has_time ? gps_time_text() : "none yet");
  h += s;
  snprintf(s, sizeof s, "Compared    %s\n", offset_text());
  h += s;
  snprintf(s, sizeof s, "Access pt   %s at %s, %d connected\n", AP_SSID,
           WiFi.softAPIP().toString().c_str(), WiFi.softAPgetStationNum());
  h += s;
#ifdef WIFI_SSID
  if (WiFi.status() == WL_CONNECTED)
    snprintf(s, sizeof s, "Network     %s as %s, NTP %s\n", WIFI_SSID,
             WiFi.localIP().toString().c_str(), ntp_synced ? "synced" : "not synced yet");
  else
    snprintf(s, sizeof s, "Network     not joined\n");
  h += s;
#endif
  snprintf(s, sizeof s, "Uptime      %lu s, %u bytes free\n", (unsigned long)now / 1000, (unsigned)ESP.getFreeHeap());
  h += s;
}

static void page() {
  String h;
  h.reserve(7000);
  h += F("<!doctype html><meta charset=utf-8>"
         "<meta name=viewport content='width=device-width,initial-scale=1'>"
         "<meta http-equiv=refresh content=2><title>epoch-gps</title>"
         "<style>body{font:12px/1.45 ui-monospace,Menlo,monospace;margin:12px}"
         "pre{white-space:pre-wrap;margin:0 0 1.5em}h2{font-size:1em;margin:0}</style>"
         "<h2>Status</h2><pre>");
  add_status(h);
  h += F("</pre><h2>Log, newest first</h2><pre>");
  for (int i = log_count - 1; i >= 0; i--) {
    add_escaped(h, log_line(i));
    h += '\n';
  }
  h += F("</pre><h2>Last sentences from the GPS, newest first</h2><pre>");
  for (int i = 0; i < raw_count; i++) {
    add_escaped(h, raw_lines[(raw_next + RAW_LINES - 1 - i) % RAW_LINES]);
    h += '\n';
  }
  h += F("</pre>");
  web.send(200, "text/html", h);
}

// The log as plain text, oldest first, for curl.
static void log_text() {
  String h;
  h.reserve(log_count * 80 + 600);
  add_status(h);
  h += '\n';
  for (uint8_t i = 0; i < log_count; i++) {
    h += log_line(i);
    h += '\n';
  }
  web.send(200, "text/plain", h);
}

// ----

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);
  gps.begin(GPS_BAUD, SWSERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX, false, 256);
  Serial.println();
  say("gps-test: listening on D2 at %lu baud", (unsigned long)GPS_BAUD);
  start_wifi();
  web.on("/", page);
  web.on("/log", log_text);
  web.begin();
}

void loop() {
  static uint32_t last_summary;
  poll_gps();
  watch_wifi();
  web.handleClient();
  update_led();
  if (millis() - last_summary >= 15000) {
    last_summary = millis();
    summary();
  }
}
