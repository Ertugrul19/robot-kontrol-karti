# Custom symbols + footprint for robot_kontrol_karti
import copy
from sx import Sym, find, find1, dump

S = Sym


def fnt(size=1.27):
    return [S('effects'), [S('font'), [S('size'), size, size]]]


def prop(name, val, x=0.0, y=0.0, hide=False, rot=0):
    p = [S('property'), name, val, [S('at'), x, y, rot]]
    if hide:
        p.append([S('hide'), S('yes')])
    p.append(fnt())
    return p


def pin(num, name, etype, x, y, ang, length=2.54, hide=False):
    p = [S('pin'), S(etype), S('line'), [S('at'), x, y, ang], [S('length'), length]]
    if hide:
        p.append([S('hide'), S('yes')])
    p += [[S('name'), name, fnt()], [S('number'), num, fnt()]]
    return p


def rect(x1, y1, x2, y2):
    return [S('rectangle'), [S('start'), x1, y1], [S('end'), x2, y2],
            [S('stroke'), [S('width'), 0.254], [S('type'), S('default')]],
            [S('fill'), [S('type'), S('background')]]]


def boxsym(name, ref, value, fp, left, right, bottom=(), top=(), width=20.32, desc=''):
    """left/right: list of (num,name,type) top->bottom, None = gap"""
    hw = width / 2
    n = max(len(left), len(right))
    ytop = 2.54 * ((n - 1) // 2) + 2.54 * ((n - 1) % 2)
    ytop = round(ytop / 2.54) * 2.54
    ybot = ytop - 2.54 * (n - 1)
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append(pin(p[0], p[1], p[2], -hw - 2.54, ytop - 2.54 * i, 0))
    for i, p in enumerate(right):
        if p:
            pins.append(pin(p[0], p[1], p[2], hw + 2.54, ytop - 2.54 * i, 180))
    by = ybot - 2.54 - (2.54 if bottom else 0)
    bx0 = -2.54 * (len(bottom) - 1) / 2
    for i, p in enumerate(bottom):
        pins.append(pin(p[0], p[1], p[2], round((bx0 + 2.54 * i) / 1.27) * 1.27, by - 2.54, 90, hide=p[3] if len(p) > 3 else False))
    ty = ytop + 2.54 + (2.54 if top else 0)
    tx0 = -2.54 * (len(top) - 1) / 2
    for i, p in enumerate(top):
        pins.append(pin(p[0], p[1], p[2], round((tx0 + 2.54 * i) / 1.27) * 1.27, ty + 2.54, 270))
    body_top = ty if top else ytop + 2.54
    body_bot = by if bottom else ybot - 2.54
    sym = [S('symbol'), name,
           [S('pin_names'), [S('offset'), 1.016]],
           [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')], [S('on_board'), S('yes')],
           prop('Reference', ref, -hw, body_top + 1.27),
           prop('Value', value, -hw, body_bot - 1.27),
           prop('Footprint', fp, 0, 0, True),
           prop('Datasheet', '', 0, 0, True),
           prop('Description', desc, 0, 0, True),
           [S('symbol'), name + '_0_1', rect(-hw, body_top, hw, body_bot)],
           [S('symbol'), name + '_1_1'] + pins]
    return sym


def drv8701e():
    left = [('1', 'VM', 'power_in'), ('2', 'VCP', 'passive'), ('3', 'CPH', 'passive'), ('4', 'CPL', 'passive'),
            None, ('7', 'AVDD', 'power_out'), ('8', 'DVDD', 'power_out'), ('6', 'VREF', 'input'), ('12', 'IDRIVE', 'input'),
            None, ('13', 'nSLEEP', 'input'), ('14', 'EN', 'input'), ('15', 'PH', 'input'),
            ('9', 'nFAULT', 'open_collector'), ('10', 'SNSOUT', 'open_collector'), ('11', 'SO', 'output')]
    right = [('17', 'GH1', 'output'), ('18', 'SH1', 'input'), ('19', 'GL1', 'output'), None,
             ('24', 'GH2', 'output'), ('23', 'SH2', 'input'), ('22', 'GL2', 'output'), None,
             ('21', 'SP', 'input'), ('20', 'SN', 'input')]
    bottom = [('5', 'GND', 'power_in'), ('16', 'GND', 'passive'), ('25', 'PAD', 'passive')]
    return boxsym('DRV8701E', 'U', 'DRV8701ERGER',
                  'Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm_ThermalVias',
                  left, right, bottom, width=17.78,
                  desc='Brushed DC H-bridge gate driver, PH/EN, 5.9-45V, VQFN-24 (RGE)')


DEVKIT_L = ['EN', 'VP_IO36', 'VN_IO39', 'IO34', 'IO35', 'IO32', 'IO33', 'IO25', 'IO26', 'IO27', 'IO14', 'IO12', 'IO13', 'GND', 'VIN']
DEVKIT_R = ['IO23', 'IO22', 'TX0_IO1', 'RX0_IO3', 'IO21', 'IO19', 'IO18', 'IO5', 'TX2_IO17', 'RX2_IO16', 'IO4', 'IO2', 'IO15', 'GND', '3V3']


def devkit():
    def t(n):
        return 'power_in' if n in ('GND', 'VIN') else ('power_out' if n == '3V3' else 'bidirectional')
    left = [(str(i + 1), n, t(n)) for i, n in enumerate(DEVKIT_L)]
    right = [(str(i + 16), n, t(n)) for i, n in enumerate(DEVKIT_R)]
    return boxsym('ESP32_DevKit_30', 'U', 'ESP32_DevKit_V1_30pin', 'robot_kontrol_karti:ESP32_DevKit_V1_30pin_THT',
                  left, right, width=22.86, desc='DOIT ESP32 DevKit V1 30-pin, pins 1-15 left (EN at antenna end), 16-30 right')


def nmos_gds(qnmos):
    s = copy.deepcopy(qnmos)
    s[1] = 'NMOS_GDS'
    m = {'G': '1', 'D': '2', 'S': '3'}
    for u in find(s, 'symbol'):
        u[1] = u[1].replace('Q_NMOS', 'NMOS_GDS')
        for p in find(u, 'pin'):
            num = find1(p, 'number')
            num[1] = m[num[1]]
    for p in find(s, 'property'):
        if p[1] == 'Footprint':
            p[2] = 'Package_TO_SOT_SMD:TO-252-2'
        if p[1] == 'Description':
            p[2] = 'N-MOSFET, pin1=G pin2=D(tab) pin3=S (DPAK)'
    # drop footprint filters that reference letter pins
    s[:] = [x for x in s if not (isinstance(x, list) and x and x[0] == 'property' and x[1] == 'ki_fp_filters')]
    return s


def devkit_footprint():
    lines = ['(footprint "ESP32_DevKit_V1_30pin_THT"', '\t(version 20241229)', '\t(generator "claude_gen")', '\t(layer "F.Cu")',
             '\t(descr "DOIT ESP32 DevKit V1 30-pin, 2x15 THT, rows 25.4 mm apart. Pin 1 (EN) at antenna end. Solder directly or use 1x15 sockets.")',
             '\t(property "Reference" "REF**" (at 12.7 -12 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             '\t(property "Value" "ESP32_DevKit_V1_30pin" (at 12.7 43 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
             '\t(attr through_hole)']
    x0, x1, y0, y1 = -1.45, 26.85, -10.5, 41.0
    for (a, b) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        for layer, w in (('F.SilkS', 0.12), ('F.Fab', 0.1)):
            lines.append(f'\t(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width {w}) (type solid)) (layer "{layer}"))')
    c = 0.5
    for (a, b) in [((x0 - c, y0 - c), (x1 + c, y0 - c)), ((x1 + c, y0 - c), (x1 + c, y1 + c)), ((x1 + c, y1 + c), (x0 - c, y1 + c)), ((x0 - c, y1 + c), (x0 - c, y0 - c))]:
        lines.append(f'\t(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))')
    lines.append(f'\t(fp_line (start {x0} -3.0) (end {x1} -3.0) (stroke (width 0.1) (type dash)) (layer "F.SilkS"))')
    lines.append('\t(fp_text user "ANTEN" (at 12.7 -6.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    lines.append('\t(fp_text user "USB" (at 12.7 38.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    for i in range(15):
        for col, base in ((0.0, 1), (25.4, 16)):
            n = base + i
            shape = 'rect' if n == 1 else 'circle'
            lines.append(f'\t(pad "{n}" thru_hole {shape} (at {col} {2.54 * i:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
    lines.append(')')
    return '\n'.join(lines) + '\n'


def write_symlib(path, syms):
    lib = [S('kicad_symbol_lib'), [S('version'), 20241209], [S('generator'), 'claude_gen'], [S('generator_version'), '10.0']] + syms
    open(path, 'w', encoding='utf-8').write(dump(lib) + '\n')
