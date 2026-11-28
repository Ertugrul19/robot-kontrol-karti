import copy, uuid, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import Sym, parse, dump, find, find1
import customlib
import circuit

S = Sym
KLIB = 'C:/Program Files/KiCad/10.0/share/kicad/symbols/'
OUT = sys.argv[1]
PROJ = 'robot_kontrol_karti'
os.makedirs(OUT, exist_ok=True)
ROOT = str(uuid.uuid4())


def U():
    return str(uuid.uuid4())


_libs = {}


def kicadlib(name):
    if name not in _libs:
        _libs[name] = parse(open(KLIB + name + '.kicad_sym', encoding='utf-8').read())
    return _libs[name]


def raw(libname, name):
    for s in find(kicadlib(libname), 'symbol'):
        if s[1] == name:
            return s
    raise KeyError(libname + ':' + name)


def flatten(libname, name):
    s = copy.deepcopy(raw(libname, name))
    ext = find1(s, 'extends')
    if not ext:
        return s
    parent = flatten(libname, ext[1])
    out = copy.deepcopy(parent)
    out[1] = name
    # replace properties with child's
    childprops = find(s, 'property')
    out[:] = [x for x in out if not (isinstance(x, list) and x and x[0] == 'property')]
    idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x and x[0] == 'symbol')
    for p in reversed(childprops):
        out.insert(idx, p)
    for u in find(out, 'symbol'):
        u[1] = name + u[1][len(ext[1]):]
    return out


# ---------------------------------------------------------------- custom lib
qn = raw('Device', 'Q_NMOS')
custom = {'DRV8701E': customlib.drv8701e(), 'ESP32_DevKit_30': customlib.devkit(), 'NMOS_GDS': customlib.nmos_gds(qn)}
customlib.write_symlib(os.path.join(OUT, PROJ + '.kicad_sym'), list(custom.values()))
os.makedirs(os.path.join(OUT, PROJ + '.pretty'), exist_ok=True)
open(os.path.join(OUT, PROJ + '.pretty', 'ESP32_DevKit_V1_30pin_THT.kicad_mod'), 'w', encoding='utf-8').write(customlib.devkit_footprint())


def libsym(lib_id):
    l, n = lib_id.split(':')
    if l == PROJ:
        return copy.deepcopy(custom[n])
    return flatten(l, n)


def f(x):
    return float(x)


def pins_of(sym):
    out = {}
    for u in find(sym, 'symbol'):
        # unit 0 (common) or 1, body style 1
        parts = u[1].rsplit('_', 2)
        if parts[-2] not in ('0', '1') or parts[-1] not in ('0', '1'):
            continue
        for p in find(u, 'pin'):
            at = find1(p, 'at')
            out[find1(p, 'number')[1]] = (f(at[1]), f(at[2]), int(f(at[3])) if len(at) > 3 else 0, find1(p, 'name')[1], str(p[1]))
    return out


def body_extent(sym):
    xs, ys = [], []

    def walk(e):
        if isinstance(e, list) and e:
            if e[0] in ('property', 'pin'):
                return
            if e[0] in ('start', 'end', 'xy', 'center', 'mid') and len(e) >= 3:
                try:
                    xs.append(f(e[1])); ys.append(f(e[2]))
                except ValueError:
                    pass
            if e[0] == 'circle':
                c = find1(e, 'center'); r = find1(e, 'radius')
                if c and r:
                    xs.extend([f(c[1]) - f(r[1]), f(c[1]) + f(r[1])]); ys.extend([f(c[2]) - f(r[1]), f(c[2]) + f(r[1])])
            for x in e[1:]:
                walk(x)
    for u in find(sym, 'symbol'):
        walk(u)
    return xs, ys


OUTDIR = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}  # schematic dir (y down) away from body
LABEL_ANG = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}
STUB = 2.54
CH = 1.0  # approx char width mm for 1.27 font


def lbl_len(net):
    return len(net) * CH + 2.0


# ---------------------------------------------------------------- build parts
parts = []
used_lib = {}
for title, plist in circuit.blocks:
    for p in plist:
        sym = libsym(p['lib'])
        used_lib[p['lib']] = sym
        pins = pins_of(sym)
        for k in p['pins']:
            if k not in pins:
                raise SystemExit(f"{p['ref']}: pin {k} not in {p['lib']} (has {sorted(pins)})")
        missing = [k for k in pins if k not in p['pins']]
        if missing and p['pins']:
            raise SystemExit(f"{p['ref']}: unassigned pins {missing}")
        xs, ys = body_extent(sym)
        # local bbox in schematic orientation (y down): start with body
        bx0, bx1 = (min(xs), max(xs)) if xs else (-1, 1)
        by0, by1 = (-max(ys), -min(ys)) if ys else (-1, 1)
        for num, (px, py, ang, nm, et) in pins.items():
            sx_, sy_ = px, -py
            d = OUTDIR[ang]
            net = p['pins'].get(num)
            ext = STUB + (lbl_len(net) if net else 1.0)
            ex, ey = sx_ + d[0] * ext, sy_ + d[1] * ext
            bx0, bx1 = min(bx0, sx_, ex), max(bx1, sx_, ex)
            if d[1] == 0:
                by0, by1 = min(by0, sy_ - 1.5), max(by1, sy_ + 1.5)
            else:
                by0, by1 = min(by0, sy_, ey), max(by1, sy_, ey)
        vw = max(len(p['value']), len(p['ref'])) * CH * 1.05 / 2 + 1.0
        bx0, bx1 = min(bx0, -vw), max(bx1, vw)
        p.update(sym=sym, pinpos=pins, bbox=(bx0, by0 - 4.0, bx1, by1 + 4.0), block=title)
        parts.append(p)

# ---------------------------------------------------------------- placement (row packing per block)
G = 2.54


def snap(v):
    return round(v / G) * G


ROWS = [[(0, 400), (1, 400)], [(3, 150), (7, 210), (2, 130), (6, 300)], [(4, 400), (5, 400)], [(8, 400)]]
items = []  # sch elements
blocks_bbox = [None] * len(circuit.blocks)
ycur = 20
for row in ROWS:
    xcur = 20; rowbottom = ycur
    for bi, w in row:
        title, plist = circuit.blocks[bi]
        x0, y0 = xcur, ycur
        cx, cy, rowh = x0 + 4, y0 + 10, 0
        for p in plist:
            bx0, by0, bx1, by1 = p['bbox']
            pw, ph = bx1 - bx0 + 4, by1 - by0 + 2
            if cx + pw > x0 + w and cx > x0 + 4:
                cx = x0 + 4; cy += rowh + 3; rowh = 0
            p['at'] = (snap(cx - bx0), snap(cy - by0))
            cx += pw; rowh = max(rowh, ph)
        y1 = cy + rowh + 4
        blocks_bbox[bi] = (title, x0, y0, x0 + w, y1)
        rowbottom = max(rowbottom, y1)
        xcur += w + 8
    ycur = rowbottom + 10
NOTE_Y = ycur
print('sayfa alt siniri y=', ycur)

# ---------------------------------------------------------------- emit schematic
def fx(size=1.27, justify=None, hide=False):
    e = [S('effects'), [S('font'), [S('size'), size, size]]]
    if justify:
        e.append([S('justify')] + [S(j) for j in justify])
    if hide:
        e.append([S('hide'), S('yes')])
    return e


def sprop(name, val, x, y, hide=False, ang=0, justify=None):
    p = [S('property'), name, val, [S('at'), x, y, ang]]
    if hide:
        p.append([S('hide'), S('yes')])
    p.append(fx(justify=justify))
    return p


lib_symbols = [S('lib_symbols')]
for lid, sym in sorted(used_lib.items()):
    s = copy.deepcopy(sym)
    s[1] = lid
    lib_symbols.append(s)

sch = [S('kicad_sch'), [S('version'), 20250114], [S('generator'), 'eeschema'], [S('generator_version'), '10.0'],
       [S('uuid'), ROOT], [S('paper'), 'A1'],
       [S('title_block'), [S('title'), 'Robot Kontrol Karti - ESP32 + 2x DRV8701 H-kopru'], [S('date'), '2026-11-22'], [S('rev'), '0.1'],
        [S('comment'), 1, 'Giris 6S max (25.2V), motor tepe akimi 20A/kanal'],
        [S('comment'), 2, 'Uretildi: Claude Code - sematik generator v1']],
       lib_symbols]

wires, labels, ncs = [], [], []
netpins = {}
for p in parts:
    X, Y = p['at']
    bx0, by0, bx1, by1 = p['bbox']
    ref = p['ref']
    is_pwr = ref.startswith('#')
    inst = [S('symbol'), [S('lib_id'), p['lib']], [S('at'), X, Y, 0], [S('unit'), 1],
            [S('exclude_from_sim'), S('no')], [S('in_bom'), S('no') if is_pwr else S('yes')], [S('on_board'), S('no') if is_pwr else S('yes')],
            [S('dnp'), S('yes') if p.get('dnp') else S('no')], [S('uuid'), U()],
            sprop('Reference', ref, X, snap(Y + by0 + 2.5), hide=is_pwr),
            sprop('Value', p['value'], X, Y + by1 - 2.0),
            sprop('Footprint', p['fp'], X, Y, hide=True),
            sprop('Datasheet', '', X, Y, hide=True)]
    if p.get('LCSC'):
        inst.append(sprop('LCSC', p['LCSC'], X, Y, hide=True))
    if p.get('note'):
        inst.append(sprop('Not', p['note'], X, Y, hide=True))
    for num in p['pinpos']:
        inst.append([S('pin'), num, [S('uuid'), U()]])
    inst.append([S('instances'), [S('project'), PROJ, [S('path'), '/' + ROOT, [S('reference'), ref], [S('unit'), 1]]]])
    items.append(inst)
    for num, (px, py, ang, nm, et) in p['pinpos'].items():
        sx_, sy_ = X + px, Y - py
        net = p['pins'].get(num)
        if net is None:
            ncs.append([S('no_connect'), [S('at'), sx_, sy_], [S('uuid'), U()]])
            continue
        d = OUTDIR[ang]
        ex, ey = sx_ + d[0] * STUB, sy_ + d[1] * STUB
        wires.append([S('wire'), [S('pts'), [S('xy'), sx_, sy_], [S('xy'), ex, ey]], [S('stroke'), [S('width'), 0], [S('type'), S('default')]], [S('uuid'), U()]])
        la = LABEL_ANG[d]
        just = ['right', 'bottom'] if la in (180, 270) else ['left', 'bottom']
        labels.append([S('label'), net, [S('at'), ex, ey, la], [S('fields_autoplaced'), S('yes')], fx(justify=just), [S('uuid'), U()]])
        netpins.setdefault(net, []).append(f'{ref}.{num}')

for title, x0, y0, x1, y1 in blocks_bbox:
    items.append([S('rectangle'), [S('start'), x0, y0], [S('end'), x1, y1], [S('stroke'), [S('width'), 0], [S('type'), S('dash')]], [S('fill'), [S('type'), S('none')]], [S('uuid'), U()]])
    items.append([S('text'), title, [S('exclude_from_sim'), S('no')], [S('at'), x0 + 2, y0 + 4, 0], fx(2.0, justify=['left', 'bottom']), [S('uuid'), U()]])

notes = ('NOTLAR:\n'
         '1) SN pinleri GND netinde ama sont direncinin GND ucuna Kelvin hatla baglanmali (layout).\n'
         '2) Q9/Q10 ters polarite + ON/OFF: SW1 acilinca gate R1/C1 ile yavas sarj olur -> DRV8701 VM yukselme hizi < 2 V/us sarti saglanir.\n'
         '3) DRV8701 SO cikisi 4.7k/10k ile bolunur (4.8V -> 3.27V). 20A ~ 0.85V ADC.\n'
         '4) IO2/IO12 strapping pinleri pull-down ile acilista LOW tutulur. IO34/35/36/39 sadece giris.\n'
         '5) Sigorta (30A) pil kablosu uzerinde, kart disinda.')
items.append([S('text'), notes, [S('exclude_from_sim'), S('no')], [S('at'), 450, NOTE_Y - 70, 0], fx(1.8, justify=['left', 'top']), [S('uuid'), U()]])

sch += wires + labels + ncs + items
sch.append([S('sheet_instances'), [S('path'), '/', [S('page'), '1']]])
sch.append([S('embedded_fonts'), S('no')])
open(os.path.join(OUT, PROJ + '.kicad_sch'), 'w', encoding='utf-8').write(dump(sch) + '\n')

# single-pin nets are suspicious
for n, l in sorted(netpins.items()):
    if len(l) < 2:
        print('UYARI tek baglantili net:', n, l)
print('parts', len(parts), 'nets', len(netpins))
