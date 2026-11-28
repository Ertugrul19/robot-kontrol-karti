import re, sys

src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding='utf-8').read()

# 1) planes: keep B.Cu GND plane; F.Cu planes -> protected polygon wires (obstacles for other nets)
plane_re = re.compile(r'\(plane (\S+) \(polygon (\S+) 0 ([^()]*)\)\)\s*', re.S)
wires = []


def repl(m):
    net, layer, coords = m.group(1), m.group(2), m.group(3)
    if layer == 'B.Cu':
        return m.group(0)
    nums = coords.split()
    xs = [float(v) for v in nums[0::2]]
    ys = [float(v) for v in nums[1::2]]
    if net == '/GND' and max(xs) - min(xs) > 100000:   # full F.Cu GND fill: drop
        return ''
    # Freerouting ignores polygon wires -> hatch the zone with protected path wires of the same net
    pts = list(zip(xs, ys))
    W, S = 1000, 800
    for y in hatch_rows(pts, W, S):
        for a, b in intervals_rect(pts, y, W):
            if b - a >= 0:
                wires.append('    (wire (path %s %d %d %d %d %d)(net %s)(type protect))\n' % (layer, W, a, y, b, y, net))
    return ''


def xcuts(pts, y):
    xs = []
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if (y1 <= y < y2) or (y2 <= y < y1):
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]


def isect(A, B):
    out = []
    for a0, a1 in A:
        for b0, b1 in B:
            lo, hi = max(a0, b0), min(a1, b1)
            if hi > lo:
                out.append((lo, hi))
    return out


def intervals_rect(pts, y, W):
    h = W / 2 - 1
    iv = xcuts(pts, y)
    for yy in (y - h, y - h / 2, y + h / 2, y + h):
        iv = isect(iv, xcuts(pts, yy))
    return [(a + W / 2 + 1, b - W / 2 - 1) for a, b in iv]


def hatch_rows(pts, W, S):
    ys = [q[1] for q in pts]
    y, top = min(ys) + W / 2 + 1, max(ys) - W / 2 - 1
    rows = []
    while y < top:
        rows.append(int(y)); y += S
    rows.append(int(top))
    return rows


t = plane_re.sub(repl, t)
t = t.replace('  (wiring\n', '  (wiring\n' + ''.join(wires), 1)

# 2) net classes
CLS = {
    'PWR': (500, 200, ['/+5V', '/DEVKIT_VIN', '/+3V3', '/+3V3_ESP', '/VS_PORT', '/BUCK_SW']),
    'VB': (400, 200, ['/VBAT']),
    'DRV': (250, 150, ['/GH1_A', '/GH2_A', '/GL1_A', '/GL2_A', '/GH1_B', '/GH2_B', '/GL1_B', '/GL2_B',
                       '/GATE_SW']),
    'GNDC': (250, 200, ['/GND']),
    'SNS': (300, 150, ['/OUT1_A', '/OUT2_A', '/OUT1_B', '/OUT2_B', '/SP_A', '/SP_B']),
}
m = re.search(r'\(class kicad_default (.*?)\(circuit', t, re.S)
names = m.group(1)
for _, (_, _, nets) in CLS.items():
    for n in nets:
        names = re.sub(r'(?<=\s)' + re.escape(n) + r'(?=\s)', ' ', ' ' + names + ' ')
t = t[:m.start(1)] + names.strip() + '\n      ' + t[m.end(1):]
blocks = ''
for name, (w, c, nets) in CLS.items():
    blocks += ('    (class %s %s\n      (circuit\n        (use_via "Via[0-1]_600:300_um")\n      )\n'
               '      (rule\n        (width %d)\n        (clearance %d)\n      )\n    )\n') % (name, ' '.join(nets), w, c)
i = t.index('  (wiring')
j = t.rindex('  )', 0, i)          # end of (network ...)
t = t[:j] + blocks + t[j:]
open(dst, 'w', encoding='utf-8').write(t)
print('wires', len(wires))
