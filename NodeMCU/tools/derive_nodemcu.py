"""Derive the NodeMCU variant's netlist from the KiCad netlist of the Mega build.

Only the controller side changes: J1 becomes a NodeMCU, and a 74AHCT125 (U6)
buffers DIN, CLK and LOAD from 3.3 V to 5 V. The 5 V rail can be fed from the
NodeMCU's USB (VU, through D2) or from a 5 V supply on J4 (through D1); J4 also
feeds the NodeMCU's VIN, which has its own diode on the LoLin board. A brightness
pot (RV1) sits across the NodeMCU's 3.3 V and GND with its wiper on A0. An optional
GPS module (U7, GY-GPS6MV2) runs on the same 3.3 V, its TX into D2 and its RX from D1.
Everything from the MAX7219 inputs onward is copied unchanged.

usage: derive_nodemcu.py nets.json > nets-nodemcu.json
"""
import json, sys

d = json.load(open(sys.argv[1]))
U6 = {1: '1OE', 2: '1A', 3: '1Y', 4: '2OE', 5: '2A', 6: '2Y', 7: 'GND',
      8: '3Y', 9: '3A', 10: '3OE', 11: '4Y', 12: '4A', 13: '4OE', 14: 'VCC'}
u6 = lambda n: ['U6', str(n), U6[n]]
J1 = lambda name: ['J1', name, name]
D = lambda ref, n: [ref, str(n), {1: 'K', 2: 'A'}[n]]       # KiCad diode footprints: pad 1 is the cathode
RV = lambda n: ['RV1', str(n), {1: '1', 2: 'W', 3: '3'}[n]]  # pot: wiper is pin 2; clockwise turns it toward pin 3
GPS = lambda n: ['U7', str(n), {1: 'VCC', 2: 'RX', 3: 'TX', 4: 'GND'}[n]]  # GY-GPS6MV2 header, in its pin order

# Mega pin -> (net, replacement pin on the 5 V side, new 3.3 V net)
# Channels are picked so the drawn routes cross as little as possible.
swap = {'D12': ('DIN', u6(6), ('DIN_3V3', [J1('D7'), u6(5)])),
        'D11': ('CLK', u6(8), ('CLK_3V3', [J1('D5'), u6(9)])),
        'D10': ('LOAD', u6(3), ('LOAD_3V3', [J1('D6'), u6(2)])),
        '5V': ('+5V', [D('D1', 1), D('D2', 1)], None),
        'GND': ('GND', J1('G'), None)}
extra = {'+5V': [u6(14), u6(13), u6(12), ['C5', '1', '']],      # channel 4 unused: disabled, input tied high
         'GND': [u6(7), u6(1), u6(4), u6(10), ['C5', '2', ''], ['J4', '2', 'GND'], RV(1), GPS(4)]}  # channels 1-3 enabled
# The two 5 V inputs, each through a Schottky diode so neither can feed the other.
power = [dict(name='USB_5V', pins=[J1('VU'), D('D2', 2)]),
         dict(name='EXT_5V', pins=[['J4', '1', '+5V'], D('D1', 2), J1('VIN')])]
# Brightness pot: clockwise raises the wiper toward 3.3 V, and the firmware turns that into intensity.
pot = [dict(name='3V3', pins=[J1('3V'), RV(3), GPS(1)]),
       dict(name='POT', pins=[J1('A0'), RV(2)])]
# GPS: 3.3 V logic both ways, so no level shifting. D1 and D2 have no role at boot.
gps = [dict(name='GPS_TX', pins=[GPS(3), J1('D2')]),
       dict(name='GPS_RX', pins=[J1('D1'), GPS(2)])]

nets = []
for n in d['nets']:
    pins = []
    for p in n['pins']:
        if p[0] == 'J1':
            net, rep, new = swap.pop(p[1])
            assert net == n['name'], (net, n['name'])
            pins += rep if isinstance(rep[0], list) else [rep]
            if new:
                nets.append(dict(name=new[0], pins=new[1]))
        else:
            pins.append(p)
    pins += extra.get(n['name'], [])
    nets.append(dict(name=n['name'], pins=pins))
assert not swap, swap
nets += power + pot + gps
nets.sort(key=lambda n: (n['name'] is None, n['name'] or ''))
parts = {k: v for k, v in d['parts'].items() if k != 'J1'}
parts['J1'] = dict(value='NodeMCU ESP-12E (CH340)')
parts['U6'] = dict(value='74AHCT125')
parts['C5'] = dict(value='100nF')
parts['D1'] = parts['D2'] = dict(value='1N5817')
parts['J4'] = dict(value='5V in')
parts['RV1'] = dict(value='100k lin')
parts['U7'] = dict(value='GY-GPS6MV2')
json.dump(dict(parts=parts, nets=nets, nocon_pins=d['nocon_pins'] + [u6(11)]), sys.stdout, indent=1, ensure_ascii=False)
