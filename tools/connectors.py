"""Pin maps shared by the main board, the display board and the docs.

Each header is a single row of male pins. A strip of female-to-female Dupont wires
joins pin N to pin N, so both boards use the same map. The orders alternate between
the MAX7219's two pin rows, which keeps the main board's routing short.
"""
# J2: MAX7219 A (U1) to the two 5641AS (U3, U4).
J2_PINS = {1: 'U1_SEG_D', 2: 'U1_DIG0', 3: 'U1_SEG_DP', 4: 'U1_DIG4', 5: 'U1_SEG_E', 6: 'U1_DIG6',
           7: 'U1_SEG_C', 8: 'U1_DIG2', 9: 'U1_SEG_G', 10: 'U1_DIG3', 11: 'U1_SEG_B', 12: 'U1_DIG7',
           13: 'U1_SEG_F', 14: 'U1_DIG5', 15: 'U1_SEG_A', 16: 'U1_DIG1'}
# J3: MAX7219 B (U2) to the 5261AS (U5).
J3_PINS = {1: 'U2_SEG_D', 2: 'U2_DIG0', 3: 'U2_SEG_DP', 4: 'U2_SEG_E', 5: 'U2_SEG_C', 6: 'U2_SEG_G',
           7: 'U2_SEG_B', 8: 'U2_SEG_F', 9: 'U2_SEG_A', 10: 'U2_DIG1'}

# The NodeMCU's pins in pad order: pads 1-15 are NODEMCU_LEFT, 16-30 NODEMCU_RIGHT, both from the USB end.
NODEMCU_LEFT = ['3V', 'G', 'TX', 'RX', 'D8', 'D7', 'D6', 'D5', 'G', '3V', 'D4', 'D3', 'D2', 'D1', 'D0']
NODEMCU_RIGHT = ['VIN', 'G', 'RST', 'EN', '3V', 'G', 'SK', 'SD', 'SC', 'S1', 'S2', 'S3', 'VU', 'G', 'A0']

# NodeMCU_LoLin_V3 footprint pad numbers for the pins the clock uses.
# The three 3V pads are joined on the NodeMCU, so the board uses one of them.
NODEMCU_PADS = {'D7': ['6'], 'D6': ['7'], 'D5': ['8'], 'VU': ['28'], 'VIN': ['16'], 'G': ['2', '9', '17', '21', '29'],
                '3V': ['10'], 'A0': ['30'], 'D2': ['13'], 'D1': ['14']}


def label(net):
    """Short pin label for silkscreen and docs: U1_SEG_DP -> DP, U1_DIG3 -> DIG3."""
    return net.split('_', 1)[1].replace('SEG_', '')
