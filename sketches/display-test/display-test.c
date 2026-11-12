// Epoch Clock display test for an Arduino Nano (ATmega328P, 16 MHz).
//
// Starts on 1234567890 and adds one to every digit (mod 10) once a second.
// Pins: D12 DIN, D11 CLK, D10 LOAD, wired straight to the MAX7219s. The D13 LED
// toggles on each step, so the program is visibly running even if the
// display wiring is wrong. Serial (9600 baud) logs each boot and step.
//
// The chain is DIN -> device 0 (places 10^7..10^0 on DIG7..DIG0) -> DOUT ->
// device 1 (places 10^9..10^8 on DIG1..DIG0). Every write clocks out 32 bits,
// so it works with or without device 1 fitted.
//
// The configuration is re-sent every second, so a chip knocked into a bad
// state (display test, shutdown, wrong decode) by a glitch recovers.

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define LOAD PB2 // D10
#define CLK PB3  // D11
#define DIN PB4  // D12
#define LED PB5  // D13

#define CHIPS 2
#define PLACES 10

enum {
  REG_NOOP = 0x00,
  REG_DIGIT0 = 0x01,
  REG_DECODE = 0x09,
  REG_INTENSITY = 0x0A,
  REG_SCAN_LIMIT = 0x0B,
  REG_SHUTDOWN = 0x0C,
  REG_DISPLAY_TEST = 0x0F,
};

static void uart_init(void) {
  UCSR0A = _BV(U2X0);
  UBRR0 = 207; // 9600 baud at 16 MHz with U2X
  UCSR0B = _BV(TXEN0);
  UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
}

static void uart_putc(char c) {
  loop_until_bit_is_set(UCSR0A, UDRE0);
  UDR0 = c;
}

static void uart_puts(const char *s) {
  while (*s)
    uart_putc(*s++);
}

static void uart_puthex(uint8_t n) {
  const char *hex = "0123456789ABCDEF";
  uart_putc(hex[n >> 4]);
  uart_putc(hex[n & 0x0F]);
}

// Clocked at roughly the speed of Arduino's shiftOut(), well inside the
// MAX7219's limits even with long breadboard wires.
static void shift16(uint16_t word) {
  for (int8_t bit = 15; bit >= 0; bit--) {
    if (word & (1u << bit))
      PORTB |= _BV(DIN);
    else
      PORTB &= ~_BV(DIN);
    _delay_us(1);
    PORTB |= _BV(CLK); // MAX7219 samples DIN on the rising edge
    _delay_us(1);
    PORTB &= ~_BV(CLK);
  }
}

// The first word clocked out ends up in the chip farthest down the chain,
// so send device CHIPS-1 first and device 0 last.
static void write_chip(uint8_t chip, uint8_t reg, uint8_t value) {
  PORTB &= ~_BV(LOAD);
  _delay_us(1);
  for (int8_t i = CHIPS - 1; i >= 0; i--)
    shift16(i == chip ? ((uint16_t)reg << 8) | value : REG_NOOP << 8);
  _delay_us(1);
  PORTB |= _BV(LOAD); // latch
  _delay_us(1);
}

static void write_all(uint8_t reg, uint8_t value) {
  for (uint8_t chip = 0; chip < CHIPS; chip++)
    write_chip(chip, reg, value);
}

// digits[p] is the digit at place 10^p.
static void show(const uint8_t digits[PLACES]) {
  for (uint8_t p = 0; p < PLACES; p++) {
    uint8_t chip = p < 8 ? 0 : 1;
    uint8_t dig = p < 8 ? p : p - 8;
    write_chip(chip, REG_DIGIT0 + dig, digits[p]);
  }
}

static void configure(void) {
  write_all(REG_DISPLAY_TEST, 0);
  write_all(REG_SCAN_LIMIT, 7); // scan all 8 digits, as in the final build
  write_all(REG_DECODE, 0xFF);  // Code B font on every digit
  write_all(REG_INTENSITY, 0x07);
  write_all(REG_SHUTDOWN, 1); // normal operation
}

int main(void) {
  uint8_t reset_cause = MCUSR;
  MCUSR = 0;

  DDRB |= _BV(LOAD) | _BV(CLK) | _BV(DIN) | _BV(LED);
  PORTB |= _BV(LOAD);
  PORTB &= ~(_BV(CLK) | _BV(DIN));

  uart_init();
  uart_puts("\r\nboot, MCUSR=0x");
  uart_puthex(reset_cause);
  uart_puts("\r\n");

  _delay_ms(50); // let the MAX7219 power up

  // 1234567890, indexed by place: digits[0] is 10^0.
  uint8_t digits[PLACES] = {0, 9, 8, 7, 6, 5, 4, 3, 2, 1};

  for (;;) {
    configure();
    show(digits);
    for (int8_t p = PLACES - 1; p >= 0; p--)
      uart_putc('0' + digits[p]);
    uart_puts("\r\n");
    _delay_ms(1000);
    for (uint8_t p = 0; p < PLACES; p++)
      digits[p] = (digits[p] + 1) % 10;
    PORTB ^= _BV(LED);
  }
}
