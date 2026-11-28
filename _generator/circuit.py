# Circuit description for robot_kontrol_karti
# Each part: ref, lib_id, value, footprint, {pin: net}, extra
R0805 = 'Resistor_SMD:R_0805_2012Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
C1210 = 'Capacitor_SMD:C_1210_3225Metric'
SOD123 = 'Diode_SMD:D_SOD-123'
DPAK = 'Package_TO_SOT_SMD:TO-252-2'
NC = None  # no-connect marker

blocks = []  # (title, [parts])
cur = None


def block(title):
    global cur
    cur = []
    blocks.append((title, cur))


def P(ref, lib, value, fp, pins, **kw):
    cur.append(dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, **kw))


def R(ref, value, a, b, fp=R0805, **kw):
    P(ref, 'Device:R', value, fp, {'1': a, '2': b}, **kw)


def C(ref, value, a, b, fp=C0805, **kw):
    P(ref, 'Device:C', value, fp, {'1': a, '2': b}, **kw)


# ------------------------------------------------------------------ power input
block('GUC GIRISI - XT60, ters polarite + ON/OFF (low-side N-MOSFET), TVS, bulk')
P('J1', 'Connector_Generic:Conn_01x02', 'XT60PW-M (pil, 6S max)', 'Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal',
  {'1': 'BATT_NEG', '2': 'VBAT'}, LCSC='C98732', note='pad1 = -, pad2 = +')
P('Q9', 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': 'GATE_SW', '2': 'BATT_NEG', '3': 'GND'}, LCSC='C536719')
P('Q10', 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': 'GATE_SW', '2': 'BATT_NEG', '3': 'GND'}, LCSC='C536719')
P('SW1', 'Switch:SW_SPDT', 'ON/OFF', 'Button_Switch_THT:SW_Slide_SPDT_Straight_CK_OS102011MS2Q',
  {'1': 'SW_ON', '2': 'VBAT', '3': NC}, LCSC='C22355741')
R('R1', '47k', 'SW_ON', 'GATE_SW')
R('R2', '220k', 'GATE_SW', 'GND')
P('D1', 'Device:D_Zener', 'BZT52C12', SOD123, {'1': 'GATE_SW', '2': 'GND'}, LCSC='C12747')
C('C1', '1uF 50V', 'GATE_SW', 'GND')
P('D2', 'Device:D_Zener', 'SMCJ28A', 'Diode_SMD:D_SMC', {'1': 'VBAT', '2': 'GND'}, LCSC='C135158')
P('C2', 'Device:C_Polarized', '470uF 50V', 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm', {'1': 'VBAT', '2': 'GND'})
P('C3', 'Device:C_Polarized', '470uF 50V', 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm', {'1': 'VBAT', '2': 'GND'})
R('R3', '100k', 'VBAT', 'VBAT_SENSE')
R('R4', '10k', 'VBAT_SENSE', 'GND')
C('C4', '100nF', 'VBAT_SENSE', 'GND')
P('#FLG1', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'VBAT'})
P('#FLG2', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'})

# ------------------------------------------------------------------ 5V buck
block('5V BUCK - TPS54360B (TI datasheet 5V/3.5A ornegi, 600 kHz)')
P('U3', 'Regulator_Switching:TPS54360DDA', 'TPS54360BDDAR', 'Package_SO:TI_SO-PowerPAD-8_ThermalVias',
  {'1': 'BOOT', '2': 'VBAT', '3': 'BUCK_EN', '4': 'BUCK_RT', '5': 'BUCK_FB', '6': 'BUCK_COMP', '7': 'GND', '8': 'BUCK_SW', '9': 'GND'}, LCSC='C524806')
C('C5', '2.2uF 50V', 'VBAT', 'GND', fp=C1206)
C('C6', '2.2uF 50V', 'VBAT', 'GND', fp=C1206)
C('C7', '100nF 50V', 'VBAT', 'GND')
R('R5', '523k', 'VBAT', 'BUCK_EN')
R('R6', '84.5k', 'BUCK_EN', 'GND')
R('R7', '162k', 'BUCK_RT', 'GND')
R('R8', '53.6k', '+5V', 'BUCK_FB')
R('R9', '10.2k', 'BUCK_FB', 'GND')
R('R10', '13k', 'BUCK_COMP', 'BUCK_CC')
C('C8', '6.8nF', 'BUCK_CC', 'GND')
C('C9', '39pF', 'BUCK_COMP', 'GND')
C('C10', '100nF', 'BOOT', 'BUCK_SW')
P('L1', 'Device:L', '10uH 10A', 'Inductor_SMD:L_Changjiang_FXL1365', {'1': 'BUCK_SW', '2': '+5V'}, LCSC='C2847583')
P('D3', 'Device:D_Schottky', 'B560C', 'Diode_SMD:D_SMC', {'1': 'BUCK_SW', '2': 'GND'}, LCSC='C85100')
C('C11', '47uF 10V', '+5V', 'GND', fp=C1210)
C('C12', '47uF 10V', '+5V', 'GND', fp=C1210)
P('D4', 'Device:D_Schottky', 'B5819W', SOD123, {'1': 'DEVKIT_VIN', '2': '+5V'}, LCSC='C8598')
P('D7', 'Device:LED', 'PWR (yesil)', 'LED_SMD:LED_0805_2012Metric', {'1': 'GND', '2': 'PWR_LED'})
R('R13', '1k', '+5V', 'PWR_LED')
P('#FLG3', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+5V'})
P('#FLG4', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'DEVKIT_VIN'})

# ------------------------------------------------------------------ 3V3
block('3.3V SENSOR HATTI - AP2112K (600 mA)')
P('U4', 'Regulator_Linear:AP2112K-3.3', 'AP2112K-3.3', 'Package_TO_SOT_SMD:SOT-23-5',
  {'1': '+5V', '2': 'GND', '3': '+5V', '4': NC, '5': '+3V3'}, LCSC='C51118')
C('C13', '1uF', '+5V', 'GND')
C('C14', '1uF', '+3V3', 'GND')

# ------------------------------------------------------------------ ESP32
block('ESP32 DevKit V1 (30 pin, THT)')
dk = {
    '1': NC, '2': 'VBAT_SENSE', '3': 'NFAULT', '4': 'ISENSE_A', '5': 'ISENSE_B', '6': 'S1', '7': 'POT', '8': 'S2', '9': 'S3',
    '10': 'S4', '11': 'S5', '12': 'S6', '13': 'NSLEEP', '14': 'GND', '15': 'DEVKIT_VIN',
    '16': 'EN_B', '17': 'SCL', '18': NC, '19': NC, '20': 'SDA', '21': 'PH_A', '22': 'EN_A', '23': 'PH_B', '24': 'UART_TX',
    '25': 'UART_RX', '26': 'LED_DIN_3V', '27': 'BUZZER', '28': 'BUTTON', '29': 'GND', '30': '+3V3_ESP'}
P('U5', 'robot_kontrol_karti:ESP32_DevKit_30', 'ESP32 DevKit V1 30-pin', 'robot_kontrol_karti:ESP32_DevKit_V1_30pin_THT', dk)
R('R11', '10k', 'NSLEEP', 'GND', note='acilista suruculer uykuda')
R('R12', '10k', '+3V3_ESP', 'NFAULT')
R('R14', '4.7k', '+3V3_ESP', 'SDA')
R('R15', '4.7k', '+3V3_ESP', 'SCL')

# ------------------------------------------------------------------ motor drivers
for ch, u, qn in (('A', 'U1', 1), ('B', 'U2', 5)):
    block(f'MOTOR {ch} - DRV8701E + 4x IPD053N06N H-kopru, 3 mOhm sont')
    base = 20 if ch == 'A' else 50
    r = lambda k: f'R{base + k}'
    c = lambda k: f'C{base + k}'
    P(u, 'robot_kontrol_karti:DRV8701E', 'DRV8701ERGER',
      'Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm_ThermalVias',
      {'1': 'VBAT', '2': f'VCP_{ch}', '3': f'CPH_{ch}', '4': f'CPL_{ch}', '5': 'GND', '6': f'VREF_{ch}', '7': f'AVDD_{ch}',
       '8': f'DVDD_{ch}', '9': 'NFAULT', '10': NC, '11': f'SO_{ch}', '12': f'IDRIVE_{ch}', '13': 'NSLEEP', '14': f'EN_{ch}',
       '15': f'PH_{ch}', '16': 'GND', '17': f'GH1_{ch}', '18': f'OUT1_{ch}', '19': f'GL1_{ch}', '20': 'GND', '21': f'SP_{ch}',
       '22': f'GL2_{ch}', '23': f'OUT2_{ch}', '24': f'GH2_{ch}', '25': 'GND'}, LCSC='C90964')
    C(c(1), '100nF 50V', 'VBAT', 'GND')
    C(c(2), '10uF 50V', 'VBAT', 'GND', fp=C1210)
    C(c(3), '10uF 50V', 'VBAT', 'GND', fp=C1210)
    C(c(4), '1uF 16V', f'VCP_{ch}', 'VBAT')
    C(c(5), '100nF 50V X7R', f'CPH_{ch}', f'CPL_{ch}')
    C(c(6), '1uF', f'AVDD_{ch}', 'GND')
    C(c(7), '1uF', f'DVDD_{ch}', 'GND')
    R(r(1), '10k', f'AVDD_{ch}', f'VREF_{ch}')
    R(r(2), '3.9k', f'VREF_{ch}', 'GND', note='ITRIP=(VREF-0.05)/(20*0.003) ~ 21.7 A')
    R(r(3), '200k', f'IDRIVE_{ch}', 'GND', note='25 mA source / 50 mA sink')
    R(r(4), '4.7k', f'SO_{ch}', f'ISENSE_{ch}')
    R(r(5), '10k', f'ISENSE_{ch}', 'GND')
    C(c(8), '10nF', f'ISENSE_{ch}', 'GND')
    q = lambda k: f'Q{qn + k}'
    P(q(0), 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': f'GH1_{ch}', '2': 'VBAT', '3': f'OUT1_{ch}'}, LCSC='C536719')
    P(q(1), 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': f'GL1_{ch}', '2': f'OUT1_{ch}', '3': f'SP_{ch}'}, LCSC='C536719')
    P(q(2), 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': f'GH2_{ch}', '2': 'VBAT', '3': f'OUT2_{ch}'}, LCSC='C536719')
    P(q(3), 'robot_kontrol_karti:NMOS_GDS', 'IPD053N06N', DPAK, {'1': f'GL2_{ch}', '2': f'OUT2_{ch}', '3': f'SP_{ch}'}, LCSC='C536719')
    R(r(6), '3mR 2W', f'SP_{ch}', 'GND', fp='Resistor_SMD:R_2512_6332Metric', LCSC='C154669')
    P('J2' if ch == 'A' else 'J3', 'Connector:Screw_Terminal_01x02', f'MOTOR {ch}',
      'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal',
      {'1': f'OUT2_{ch}', '2': f'OUT1_{ch}'})  # 2026-11-28: klemens 180 cevrildi, kablo girisi kenara

# ------------------------------------------------------------------ UI
block('KULLANICI ARAYUZU - WS2812B x2, buzzer, buton, trimpot')
P('U6', '74xGxx:74AHCT1G125', '74AHCT1G125', 'Package_TO_SOT_SMD:SOT-23-5',
  {'1': 'GND', '2': 'LED_DIN_3V', '3': 'GND', '4': 'LED_DIN_5V', '5': '+5V'}, LCSC='C7484')
C('C15', '100nF', '+5V', 'GND')
R('R16', '330', 'LED_DIN_5V', 'LED_DIN')
P('D5', 'LED:WS2812B', 'WS2812B', 'LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm', {'1': '+5V', '2': 'LED_D2', '3': 'GND', '4': 'LED_DIN'}, LCSC='C52941391')
P('D6', 'LED:WS2812B', 'WS2812B', 'LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm', {'1': '+5V', '2': 'LED_DOUT', '3': 'GND', '4': 'LED_D2'}, LCSC='C52941391')
C('C16', '100nF', '+5V', 'GND')
C('C17', '100nF', '+5V', 'GND')
P('J15', 'Connector_Generic:Conn_01x03', 'LED SERIT', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
  {'1': 'GND', '2': '+5V', '3': 'LED_DOUT'})
P('BZ1', 'Device:Buzzer', 'Aktif buzzer 5V', 'Buzzer_Beeper:Buzzer_12x9.5RM7.6', {'1': '+5V', '2': 'BZ_N'})
P('D8', 'Device:D', '1N4148W', SOD123, {'1': '+5V', '2': 'BZ_N'}, LCSC='C81598')
P('Q13', 'Transistor_BJT:MMBT3904', 'MMBT3904', 'Package_TO_SOT_SMD:SOT-23', {'1': 'BZ_B', '2': 'GND', '3': 'BZ_N'}, LCSC='C20526')
R('R17', '1k', 'BUZZER', 'BZ_B')
R('R18', '10k', 'BUZZER', 'GND', note='IO2 strapping: acilista LOW')
P('SW2', 'Switch:SW_Push', 'BUTON', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', {'1': 'BUTTON', '2': 'GND'}, LCSC='C318884')
R('R19', '10k', '+3V3_ESP', 'BUTTON')
C('C18', '100nF', 'BUTTON', 'GND')
P('RV1', 'Device:R_Potentiometer_Trim', '10k', 'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical',
  {'1': '+3V3_ESP', '2': 'POT', '3': 'GND'}, LCSC='C49190453')
C('C19', '100nF', 'POT', 'GND')

# ------------------------------------------------------------------ sensor ports
block('SENSOR PORTLARI (GND, V, S) - besleme jumper ile 5V / 3.3V')
P('JP1', 'Connector_Generic:Conn_01x03', 'PORT BESLEME 5V|VS|3V3', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
  {'1': '+5V', '2': 'VS_PORT', '3': '+3V3'})
ports = [('S1', 'IO32 analog (ADC1)'), ('S2', 'IO25'), ('S3', 'IO26'), ('S4', 'IO27'), ('S5', 'IO14'), ('S6', 'IO12 SERVO/CIKIS')]
for i, (s, desc) in enumerate(ports):
    j = f'J{6 + i}'
    P(j, 'Connector_Generic:Conn_01x03', f'{s} {desc}', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
      {'1': 'GND', '2': 'VS_PORT', '3': f'{s}_P'})
    R(f'R{70 + i}', '330' if s == 'S6' else '1k', f'{s}_P', s)
    if s == 'S6':
        R(f'R{80 + i}', '10k', s, 'GND', note='IO12 strapping: acilista LOW olmali')
    else:
        R(f'R{80 + i}', '2k', s, 'GND', dnp=True, note='5V sensor icin bolucu (normalde takilmaz)')

block('HABERLESME - I2C x2 (3.3V), UART2')
for j in ('J12', 'J13'):
    P(j, 'Connector_Generic:Conn_01x04', 'I2C (GND,3V3,SDA,SCL)', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
      {'1': 'GND', '2': '+3V3', '3': 'SDA', '4': 'SCL'})
P('J14', 'Connector_Generic:Conn_01x04', 'UART2 (GND,5V,RX,TX)', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
  {'1': 'GND', '2': '+5V', '3': 'UART_RX_P', '4': 'UART_TX_P'})
R('R76', '330', 'UART_RX_P', 'UART_RX')
R('R77', '330', 'UART_TX_P', 'UART_TX')
for i in range(4):
    P(f'H{i + 1}', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {})
