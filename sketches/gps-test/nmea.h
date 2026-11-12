// A small NMEA 0183 parser for the sentences a u-blox NEO-6M sends by default.
// Plain C++ with no Arduino calls, so it can be tested on a computer.
#pragma once

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum NmeaKind : uint8_t { NMEA_BAD, NMEA_OTHER, NMEA_RMC, NMEA_GGA, NMEA_GSV, NMEA_TXT };

struct Nmea {
  // RMC, the only default sentence that carries the date.
  bool has_time;      // the last RMC had a date and a time
  bool fix;           // ...and status A: the receiver has a position fix
  int64_t unix_time;  // seconds since 1970-01-01 UTC, valid when has_time
  uint16_t year;
  uint8_t month, day, hour, minute, second;

  // GGA
  uint8_t quality;    // 0 no fix, 1 GPS, 2 differential GPS, 6 estimated
  uint8_t used;       // satellites used in the fix
  float hdop;         // horizontal dilution of precision: lower is better

  // GSV, updated once a complete group of GSV sentences has arrived.
  uint8_t in_view;    // satellites the almanac says are above the horizon
  uint8_t heard;      // of those, how many the receiver is tracking (SNR > 0)
  uint8_t best_snr;   // strongest signal, dB-Hz: 25 is weak, 40+ is good
  uint8_t gsv_heard, gsv_best; // running totals while a group arrives

  const char *text;   // TXT message, points into the parsed line
};

// Days from 1970-01-01 to y-m-d (Howard Hinnant's days_from_civil).
static inline int32_t nmea_days_from_civil(int32_t y, uint32_t m, uint32_t d) {
  y -= m <= 2;
  const int32_t era = (y >= 0 ? y : y - 399) / 400;
  const uint32_t yoe = (uint32_t)(y - era * 400);
  const uint32_t doy = (153 * (m > 2 ? m - 3 : m + 9) + 2) / 5 + d - 1;
  const uint32_t doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (int32_t)doe - 719468;
}

static inline int nmea_hex(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}

// The two digits at s as a number, or -1. Stops at the end of the string.
static inline int nmea_2digits(const char *s) {
  if (s[0] < '0' || s[0] > '9' || s[1] < '0' || s[1] > '9') return -1;
  return (s[0] - '0') * 10 + (s[1] - '0');
}

// Checks the "$...*hh" frame and that hh is the XOR of everything between.
static inline bool nmea_checksum_ok(const char *s) {
  if (*s++ != '$') return false;
  uint8_t sum = 0;
  while (*s && *s != '*') sum ^= (uint8_t)*s++;
  if (*s != '*') return false;
  int hi = nmea_hex(s[1]);
  int lo = hi < 0 ? -1 : nmea_hex(s[2]);
  return lo >= 0 && s[3] == 0 && (hi << 4 | lo) == sum;
}

// Splits s in place at commas and cuts off the checksum. Empty fields stay
// as empty strings, unlike with strtok.
static inline uint8_t nmea_split(char *s, char *f[], uint8_t max) {
  uint8_t n = 0;
  f[n++] = s;
  for (; *s && *s != '*'; s++) {
    if (*s == ',') {
      *s = 0;
      if (n < max) f[n++] = s + 1;
    }
  }
  *s = 0;
  return n;
}

static inline void nmea_rmc(char *f[], uint8_t n, Nmea &g) {
  g.has_time = false;
  g.fix = false;
  if (n < 10) return;
  const char *t = f[1], *d = f[9];
  int hh, mi, ss, dd, mo, yy;
  if ((hh = nmea_2digits(t)) < 0 || (mi = nmea_2digits(t + 2)) < 0 || (ss = nmea_2digits(t + 4)) < 0) return;
  if ((dd = nmea_2digits(d)) < 0 || (mo = nmea_2digits(d + 2)) < 0 || (yy = nmea_2digits(d + 4)) < 0) return;
  if (hh > 23 || mi > 59 || ss > 60 || dd < 1 || dd > 31 || mo < 1 || mo > 12) return; // 60: leap second
  g.year = 2000 + yy;
  g.month = mo;
  g.day = dd;
  g.hour = hh;
  g.minute = mi;
  g.second = ss;
  g.unix_time = (int64_t)nmea_days_from_civil(g.year, mo, dd) * 86400 + hh * 3600 + mi * 60 + ss;
  g.has_time = true;
  g.fix = f[2][0] == 'A';
}

static inline void nmea_gga(char *f[], uint8_t n, Nmea &g) {
  if (n < 9) return;
  g.quality = atoi(f[6]);
  g.used = atoi(f[7]);
  g.hdop = atof(f[8]);
}

// A group is 1-4 sentences of up to four satellites each: number, elevation,
// azimuth, SNR. The SNR is empty for a satellite that isn't being tracked.
static inline void nmea_gsv(char *f[], uint8_t n, Nmea &g) {
  if (n < 4) return;
  int total = atoi(f[1]), index = atoi(f[2]);
  if (index == 1) {
    g.gsv_heard = 0;
    g.gsv_best = 0;
  }
  for (uint8_t i = 7; i < n; i += 4) {
    int snr = atoi(f[i]);
    if (snr > 0) {
      g.gsv_heard++;
      if (snr > g.gsv_best) g.gsv_best = snr;
    }
  }
  if (index == total) {
    g.in_view = atoi(f[3]);
    g.heard = g.gsv_heard;
    g.best_snr = g.gsv_best;
  }
}

// Parses one sentence, without the line ending, and modifies it in place.
static inline NmeaKind nmea_parse(char *s, Nmea &g) {
  if (!nmea_checksum_ok(s)) return NMEA_BAD;
  char *f[24];
  uint8_t n = nmea_split(s, f, sizeof f / sizeof f[0]);
  if (strlen(f[0]) != 6) return NMEA_OTHER; // "$GPRMC": $, talker, type
  const char *type = f[0] + 3;
  if (!strcmp(type, "RMC")) return nmea_rmc(f, n, g), NMEA_RMC;
  if (!strcmp(type, "GGA")) return nmea_gga(f, n, g), NMEA_GGA;
  if (!strcmp(type, "GSV")) return nmea_gsv(f, n, g), NMEA_GSV;
  if (!strcmp(type, "TXT") && n >= 5) return g.text = f[4], NMEA_TXT;
  return NMEA_OTHER;
}
