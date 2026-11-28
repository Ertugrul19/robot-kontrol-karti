# Build robot_kontrol_karti.kicad_pcb from netlist + layout.py (run with KiCad's python)
import os, sys, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from netparse import load
from fpinfo import fpload
import layout as L
importlib.reload(L)

OUT = sys.argv[1] if len(sys.argv) > 1 else 'test.kicad_pcb'
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(L.OX + x), mm(L.OY + y))


comps, nets = load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'net.net'))
board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

# nets
NI = {}
for name in nets:
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    NI[name] = ni
pinnet = {}
for name, nodes in nets.items():
    for ref, pin in nodes:
        pinnet[(ref, pin)] = name


def net(n):
    return NI['/' + n] if '/' + n in NI else NI[n]


# footprints
missing = []
for ref, c in sorted(comps.items()):
    if ref not in L.PL:
        missing.append(ref)
        continue
    lib, name = c['fp'].split(':')
    fp = fpload(c['fp'])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(c['value'])
    fp.SetPath(pcbnew.KIID_PATH('/' + c['tstamp']))
    fp.SetSheetname('/')
    fp.SetSheetfile('robot_kontrol_karti.kicad_sch')
    x, y, r = L.PL[ref]
    board.Add(fp)
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(r)
    for pad in fp.Pads():
        k = (ref, pad.GetNumber())
        if k in pinnet:
            pad.SetNet(NI[pinnet[k]])
        if ref in ('U1', 'U2', 'U3') and pad.GetNumber() in ('25', '9'):
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if ref in ('U1', 'U2') and pad.GetDrillSize().x > 0 and pcbnew.ToMM(pad.GetDrillSize().x) < 0.3:
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.3), mm(0.3)))
            pad.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
if missing:
    print('NOT PLACED:', missing)

# outline
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*b))
    s.SetLayer(layer); s.SetWidth(mm(w))
    board.Add(s)


R = 2.0
for a, b in [((R, 0), (L.W - R, 0)), ((L.W, R), (L.W, L.H - R)), ((L.W - R, L.H), (R, L.H)), ((0, L.H - R), (0, R))]:
    seg(a, b)
for cx, cy, sx, sy in [(R, R, -1, -1), (L.W - R, R, 1, -1), (L.W - R, L.H - R, 1, 1), (R, L.H - R, -1, 1)]:
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(V(cx + sx * R, cy), V(cx + sx * R * 0.70710678, cy + sy * R * 0.70710678), V(cx, cy + sy * R))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


# zones
def zone(netname, layer, poly, prio=1, clear=0.4, minw=0.25, conn=pcbnew.ZONE_CONNECTION_FULL, name=None):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if netname:
        z.SetNet(net(netname))
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in poly:
        ol.Append(mm(L.OX + x), mm(L.OY + y))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clear))
    z.SetMinThickness(mm(minw))
    z.SetPadConnection(conn)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.5))
    if name:
        z.SetZoneName(name)
    board.Add(z)
    return z


def rotpoly(poly):
    return [L.rotB(x, y) for x, y in poly]


F, B = pcbnew.F_Cu, pcbnew.B_Cu
for key, poly in L.ZA.items():
    n = 'GND' if key.startswith('GNDSH') else key
    zone(n, F, poly, prio=3)
    nb = 'GND' if key.startswith('GNDSH') else key.replace('_A', '_B')
    zone(nb, F, rotpoly(poly), prio=3)
def polyset(poly):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for (x, y) in poly:
        ps.Append(mm(L.OX + x), mm(L.OY + y))
    return ps


vz = zone('VBAT', F, L.SPINE, prio=2)
acc = polyset(L.SPINE)
for f in L.FINGERS_A:
    acc.BooleanAdd(polyset(f))
    acc.BooleanAdd(polyset(rotpoly(f)))
for extra in getattr(L, 'VBAT_EXTRA', []):
    acc.BooleanAdd(polyset(extra))
acc.Simplify()
vz.SetOutline(acc)
zone('BATT_NEG', F, L.BATT_NEG, prio=3)
for g in L.GND_Q:
    zone('GND', F, g, prio=3)
# full ground planes
full = [(0.3, 0.3), (L.W - 0.3, 0.3), (L.W - 0.3, L.H - 0.3), (0.3, L.H - 0.3)]
zone('GND', B, full, prio=0, clear=0.3, conn=pcbnew.ZONE_CONNECTION_THT_THERMAL, name='GND_B')
zone('GND', F, full, prio=0, clear=0.3, conn=pcbnew.ZONE_CONNECTION_THT_THERMAL, name='GND_F')

# antenna keepout
z = pcbnew.ZONE(board)
z.SetIsRuleArea(True)
ls = pcbnew.LSET(); ls.AddLayer(F); ls.AddLayer(B)
z.SetLayerSet(ls)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
z.SetZoneName('ANTEN_KEEPOUT')
ol = z.Outline(); ol.NewOutline()
for x, y in L.ANT:
    ol.Append(mm(L.OX + x), mm(L.OY + y))
board.Add(z)


# vias
def via(netname, x, y, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(d)); v.SetDrill(mm(drill))
    v.SetNet(net(netname))
    board.Add(v)
    return v


def track(netname, a, b, w=0.3, layer=F):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(mm(w)); t.SetLayer(layer)
    t.SetNet(net(netname))
    board.Add(t)


for x, y in L.SHUNT_VIAS_A:
    via('GND', x, y)
    via('GND', *L.rotB(x, y))
for x, y in L.GND_Q_VIAS:
    via('GND', x, y)
# LS2 gate escapes
for n, (x, y) in L.GATEVIA_A:
    fpad = None
    ref = 'Q4'
    pos = board.FindFootprintByReference(ref).FindPadByNumber('1').GetPosition()
    px, py = pcbnew.ToMM(pos.x) - L.OX, pcbnew.ToMM(pos.y) - L.OY
    via(n, x, y); track(n, (px, py), (x, y), 0.4)
    bx, by = L.rotB(x, y)
    pos = board.FindFootprintByReference('Q8').FindPadByNumber('1').GetPosition()
    px, py = pcbnew.ToMM(pos.x) - L.OX, pcbnew.ToMM(pos.y) - L.OY
    via(n.replace('_A', '_B'), bx, by); track(n.replace('_A', '_B'), (px, py), (bx, by), 0.4)

# ---- driver cluster pre-routes (locked) : short QFN -> cap links
def padxy(ref, num):
    q = board.FindFootprintByReference(ref).FindPadByNumber(num).GetPosition()
    return (pcbnew.ToMM(q.x) - L.OX, pcbnew.ToMM(q.y) - L.OY)


def ltrack(netname, pts, w):
    for a, b2 in zip(pts[:-1], pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b2)); t.SetWidth(mm(w)); t.SetLayer(F)
        t.SetNet(net(netname)); t.SetLocked(True)
        board.Add(t)


for u, (ux, uy, ccp, cvcp, cvb) in L.CLUSTER.items():
    s = u[-1] == '1' and '_A' or '_B'
    p3, p4, p2, p1 = padxy(u, '3'), padxy(u, '4'), padxy(u, '2'), padxy(u, '1')
    ch, cl = padxy(ccp, '1'), padxy(ccp, '2')
    ltrack('CPH' + s, [p3, (p3[0], uy - 5.5), ch], 0.25)
    ltrack('CPL' + s, [p4, (p4[0], uy - 5.5), cl], 0.25)
    vc, vb = padxy(cvcp, '1'), padxy(cvcp, '2')
    ltrack('VCP' + s, [p2, (p2[0], uy - 2.9), (vc[0], uy - 3.5), vc], 0.25)
    b1, bg = padxy(cvb, '1'), padxy(cvb, '2')
    ltrack('VBAT', [p1, (p1[0], uy - 2.6), (vb[0] - 0.45, uy - 3.6), vb, b1], 0.3)
    via('GND', bg[0], bg[1] - 0.95)
    ltrack('GND', [bg, (bg[0], bg[1] - 0.95)], 0.4)
    # GND pins -> exposed pad
    for num in ('5', '16', '20'):
        q = padxy(u, num)
        dx, dy = q[0] - ux, q[1] - uy
        ex = (ux + dx * 0.55, q[1]) if abs(dx) > abs(dy) else (q[0], uy + dy * 0.55)
        ltrack('GND', [q, ex], 0.25)

# design rules
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.15)); nc.SetTrackWidth(mm(0.2))
ds.m_TrackMinWidth = mm(0.15)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.3)

pass
pass
pass
pcbnew.SaveBoard(OUT, board)
print('saved', OUT, len(board.GetFootprints()), 'fps')
