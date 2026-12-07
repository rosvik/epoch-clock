"""Each board's parts: footprint library, footprint and value, keyed by reference,
and each part's schematic symbol.

The board scripts place these footprints, and schematic.py gives the schematic
symbols the same footprints and values, so KiCad's schematic parity check can
compare the two. OFF_BOARD lists the parts that plug into a header instead of
sitting on a board: they appear in the main schematic only, next to their header.
"""
_DIP = 'Package_DIP'
_HDR = 'Connector_PinHeader_2.54mm'
_HOLE = ('MountingHole', 'MountingHole_3.2mm_M3', 'M3')

MAIN = {
    'J1': ('epoch-clock', 'NodeMCU_LoLin_V3', 'NodeMCU LoLin V3'),
    'U6': (_DIP, 'DIP-14_W7.62mm_Socket_LongPads', '74AHCT125'),
    'U1': (_DIP, 'DIP-24_W7.62mm_Socket_LongPads', 'MAX7219'),
    'U2': (_DIP, 'DIP-24_W7.62mm_Socket_LongPads', 'MAX7219'),
    'R1': ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '18k'),
    'R2': ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '18k'),
    'R3': ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '10k'),
    'R4': ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '10k'),
    'R5': ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', '10k'),
    'C1': ('Capacitor_THT', 'CP_Radial_D5.0mm_P2.00mm', '10uF'),
    'C2': ('Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF'),
    'C3': ('Capacitor_THT', 'CP_Radial_D5.0mm_P2.00mm', '10uF'),
    'C4': ('Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF'),
    'C5': ('Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm', '100nF'),
    'C6': ('Capacitor_THT', 'CP_Radial_D8.0mm_P3.50mm', '470uF'),
    'D1': ('Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal', '1N5817'),
    'D2': ('Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal', '1N5817'),
    'J2': (_HDR, 'PinHeader_1x16_P2.54mm_Vertical', 'to display J2'),
    'J3': (_HDR, 'PinHeader_1x10_P2.54mm_Vertical', 'to display J3'),
    'J4': (_HDR, 'PinHeader_1x02_P2.54mm_Vertical', '5V in'),
    'J5': (_HDR, 'PinHeader_1x03_P2.54mm_Vertical', 'brightness pot'),
    'J6': ('Connector_PinSocket_2.54mm', 'PinSocket_1x04_P2.54mm_Vertical', 'GPS module'),
    'H1': _HOLE, 'H2': _HOLE, 'H3': _HOLE, 'H4': _HOLE,
}

DISPLAY = {
    'U5': ('epoch-clock', 'Display_5261AS', '5261AS'),
    'U3': ('Display_7Segment', 'CC56-12GWA', '5641AS'),
    'U4': ('Display_7Segment', 'CC56-12GWA', '5641AS'),
    'J2': (_HDR, 'PinHeader_1x16_P2.54mm_Vertical', 'from main J2'),
    'J3': (_HDR, 'PinHeader_1x10_P2.54mm_Vertical', 'from main J3'),
    'H1': _HOLE, 'H2': _HOLE, 'H3': _HOLE, 'H4': _HOLE,
}

SYMBOLS = {
    'J1': 'epoch-clock:NodeMCU_LoLin_V3', 'U6': '74xx:74AHCT125', 'U1': 'Driver_LED:MAX7219', 'U2': 'Driver_LED:MAX7219',
    'R1': 'Device:R', 'R2': 'Device:R', 'R3': 'Device:R', 'R4': 'Device:R', 'R5': 'Device:R',
    'C1': 'Device:C_Polarized', 'C3': 'Device:C_Polarized', 'C6': 'Device:C_Polarized',
    'C2': 'Device:C', 'C4': 'Device:C', 'C5': 'Device:C', 'D1': 'Diode:1N5817', 'D2': 'Diode:1N5817',
    'J2': 'Connector_Generic:Conn_01x16', 'J3': 'Connector_Generic:Conn_01x10', 'J4': 'Connector_Generic:Conn_01x02',
    'J5': 'Connector_Generic:Conn_01x03', 'J6': 'Connector_Generic:Conn_01x04',
    'H1': 'Mechanical:MountingHole', 'H2': 'Mechanical:MountingHole', 'H3': 'Mechanical:MountingHole',
    'H4': 'Mechanical:MountingHole',
    'RV1': 'Device:R_Potentiometer', 'U7': 'epoch-clock:GY-GPS6MV2',
    'U3': 'Display_Character:CC56-12EWA', 'U4': 'Display_Character:CC56-12EWA', 'U5': 'epoch-clock:Display_5261AS',
}

# Off-board part -> the main-board header it plugs into, pin for pin.
OFF_BOARD = {'RV1': 'J5', 'U7': 'J6'}


def libraries(parts):
    """The KiCad footprint libraries a board uses, without the project's own."""
    return {lib for lib, _, _ in parts.values() if lib != 'epoch-clock'}
