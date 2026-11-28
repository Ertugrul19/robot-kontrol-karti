# sense_route.py IN.kicad_pcb OUT.kicad_pcb
# U1-23 / U2-23 (DRV8701 SH2 sense) -> OUT2_A / OUT2_B bakirina grid A* ile ince iz cizer,
# J12/J13 GND pedlerini solid baglantiya alir, zone'lari doldurur.
import pcbnew, sys, heapq, math
import numpy as np
from PIL import Image, ImageDraw

IN, OUT = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(IN)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LAYERS = [F, B]
mm, MM = pcbnew.ToMM, pcbnew.FromMM

W = 0.20          # iz genisligi
CL = 0.155        # bakir-bakir aciklik (kart default 0.15)
VIA_D, VIA_H = 0.6, 0.3
RES = 0.025       # grid mm
EDGE_CL = 0.5
COST_B = 1.6      # B.Cu adimi daha pahali (GND duzlemini bolmesin)
COST_VIA = 12.0   # mm-esdegeri

def poly_of(item, layer, inflate):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, MM(inflate), MM(0.005), pcbnew.ERROR_OUTSIDE)
    return ps

def draw_ps(draw, ps, x0, y0, val):
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        pts = [((mm(o.CPoint(k).x) - x0) / RES, (mm(o.CPoint(k).y) - y0) / RES) for k in range(o.PointCount())]
        if len(pts) > 2: draw.polygon(pts, fill=val)
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            hp = [((mm(hh.CPoint(k).x) - x0) / RES, (mm(hh.CPoint(k).y) - y0) / RES) for k in range(hh.PointCount())]
            if len(hp) > 2: draw.polygon(hp, fill=0 if val else 1)

def soft_zone(z):
    # GND dolgulari yeniden doldurulunca yeni izin etrafindan akar -> engel degil
    return z.GetNetname() == '/GND' and z.GetAssignedPriority() == 0

def route(pad, net, region, W=W, start_items=()):
    suu = set(str(x.m_Uuid.AsString()) for x in start_items)
    x0, y0, x1, y1 = region
    nx, ny = int((x1 - x0) / RES) + 1, int((y1 - y0) / RES) + 1
    trk_inf = W / 2 + CL
    via_inf = VIA_D / 2 + CL
    obs_t, obs_v, tgt, start = {}, {}, {}, {}
    for L in LAYERS:
        imgs = {k: Image.new('1', (nx, ny), 0) for k in ('t', 'v', 'g', 's')}
        d = {k: ImageDraw.Draw(v) for k, v in imgs.items()}
        for p in b.GetPads():
            if p == pad:
                if p.IsOnLayer(L): draw_ps(d['s'], poly_of(p, L, 0), x0, y0, 1)
                continue
            if not p.IsOnLayer(L) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                continue
            if p.GetNetname() == net:
                draw_ps(d['g'], poly_of(p, L, 0), x0, y0, 1)
                continue
            ex = max(0.0, mm(p.GetOwnClearance(L)) - CL + 0.02)
            for k, inf in (('t', trk_inf + ex), ('v', via_inf + ex)):
                draw_ps(d[k], poly_of(p, L, inf), x0, y0, 1)
                if p.HasHole():
                    hs = pcbnew.SHAPE_POLY_SET()
                    p.TransformHoleToPolygon(hs, MM(inf + 0.05), MM(0.005), pcbnew.ERROR_OUTSIDE)
                    draw_ps(d[k], hs, x0, y0, 1)
        for t in b.GetTracks():
            if not t.IsOnLayer(L): continue
            if str(t.m_Uuid.AsString()) in suu:
                draw_ps(d['s'], poly_of(t, L, 0), x0, y0, 1); continue
            if t.GetNetname() == net:
                draw_ps(d['g'], poly_of(t, L, 0), x0, y0, 1); continue
            ex = max(0.0, mm(t.GetOwnClearance(L)) - CL + 0.02)
            for k, inf in (('t', trk_inf + ex), ('v', via_inf + ex)):
                draw_ps(d[k], poly_of(t, L, inf), x0, y0, 1)
        for z in b.Zones():
            if z.GetIsRuleArea():
                if z.IsOnLayer(L) and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                    ps = z.Outline()
                    if z.GetDoNotAllowTracks(): draw_ps(d['t'], ps, x0, y0, 1)
                    draw_ps(d['v'], ps, x0, y0, 1)
                continue
            if not z.IsOnLayer(L): continue
            fp = z.GetFilledPolysList(L)
            if z.GetNetname() == net:
                draw_ps(d['g'], fp, x0, y0, 1); continue
            if soft_zone(z): continue
            ex = max(0.0, mm(z.GetOwnClearance(L)) - CL + 0.02)
            for k, inf in (('t', trk_inf + ex), ('v', via_inf + ex)):
                ps = pcbnew.SHAPE_POLY_SET(fp)
                ps.Inflate(MM(inf), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.005))
                draw_ps(d[k], ps, x0, y0, 1)
                # unfilled kisimlarda da zone'un icine girme
                draw_ps(d[k], z.Outline(), x0, y0, 1)
        A = {k: np.array(v, dtype=bool) for k, v in imgs.items()}
        obs_t[L] = A['t'] & ~A['s']
        obs_v[L] = A['v']
        tgt[L], start[L] = A['g'], A['s']
    # kart kenari
    e = b.GetBoardEdgesBoundingBox()
    ex0, ey0, ex1, ey1 = mm(e.GetLeft()) + EDGE_CL, mm(e.GetTop()) + EDGE_CL, mm(e.GetRight()) - EDGE_CL, mm(e.GetBottom()) - EDGE_CL
    ys, xs = np.mgrid[0:ny, 0:nx]
    X, Y = x0 + xs * RES, y0 + ys * RES
    outside = (X < ex0) | (X > ex1) | (Y < ey0) | (Y > ey1)
    for L in LAYERS: obs_t[L] |= outside; obs_v[L] |= outside
    viaok = ~(obs_v[F] | obs_v[B])
    # A*
    li = {F: 0, B: 1}; LL = [F, B]
    tg = np.stack([tgt[F], tgt[B]]); ob = np.stack([obs_t[F], obs_t[B]])
    tpts = np.argwhere(tg)
    if len(tpts) == 0: raise SystemExit('hedef bakir bolgede yok ' + net)
    tj0, ti0 = tpts[:, 1].min(), tpts[:, 2].min(); tj1, ti1 = tpts[:, 1].max(), tpts[:, 2].max()
    def h(j, i):
        dj = max(tj0 - j, 0, j - tj1); di = max(ti0 - i, 0, i - ti1)
        return math.hypot(dj, di) * RES
    openq, g, par = [], {}, {}
    for l0, L0 in ((0, F), (1, B)):
        for (j, i) in np.argwhere(start[L0]):
            n = (l0, int(j), int(i)); g[n] = 0; heapq.heappush(openq, (h(j, i), n))
    dirs = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    goal = None; n_exp = 0
    while openq:
        f, n = heapq.heappop(openq)
        l, j, i = n
        if tg[l, j, i] and not start[LL[l]][j, i]:
            goal = n; break
        n_exp += 1
        gc = g[n]
        cst = COST_B if l == 1 else 1.0
        for dj, di, c in dirs:
            jj, ii = j + dj, i + di
            if not (0 <= jj < ny and 0 <= ii < nx): continue
            if ob[l, jj, ii] and not tg[l, jj, ii]: continue
            m = (l, jj, ii); ng = gc + c * RES * cst
            if ng < g.get(m, 1e18):
                g[m] = ng; par[m] = n; heapq.heappush(openq, (ng + h(jj, ii), m))
        if viaok[j, i] and not start[F][j, i] and not start[B][j, i]:
            m = (1 - l, j, i); ng = gc + COST_VIA
            if ng < g.get(m, 1e18):
                g[m] = ng; par[m] = n; heapq.heappush(openq, (ng + h(j, i), m))
    if goal is None:
        cx, cy = int((mm(pad.GetPosition().x) - x0) / RES), int((mm(pad.GetPosition().y) - y0) / RES)
        for l, nm in ((0, 'F'), (1, 'B')):
            rgb = np.zeros((ny, nx, 3), np.uint8); rgb[ob[l]] = (200, 40, 40); rgb[tg[l]] = (40, 200, 40)
            rgb[start[LL[l]]] = (255, 255, 0)
            for (ll, jj, ii) in g:
                if ll == l: rgb[jj, ii] = (80, 120, 255)
            Image.fromarray(rgb[max(cy-120,0):cy+120, max(cx-120,0):cx+200]).resize((640, 480), Image.NEAREST).save('DBG_%s_%s.png' % (nm, net.strip('/')))
        raise SystemExit('YOL BULUNAMADI ' + net)
    path = [goal]
    while path[-1] in par: path.append(par[path[-1]])
    path.reverse()
    print(net, 'expanded', n_exp, 'len', len(path), 'cost %.1f' % g[goal])
    # segmentlere cevir
    def P(n): return pcbnew.VECTOR2I(MM(x0 + n[2] * RES), MM(y0 + n[1] * RES))
    # basta: pad merkezinden ilk hucreye
    segs, vias = [], []
    run = [path[0]]
    for a, c in zip(path, path[1:]):
        if c[0] != a[0]:
            segs.append((a[0], run)); vias.append(a); run = [c]; continue
        run.append(c)
    segs.append((path[-1][0], run))
    made = 0
    netobj = b.FindNet(net)
    for l, pts in segs:
        # collinear sadele
        simp = [pts[0]]
        for k in range(1, len(pts) - 1):
            a, m_, c = simp[-1], pts[k], pts[k + 1]
            if (m_[1] - a[1]) * (c[2] - m_[2]) != (c[1] - m_[1]) * (m_[2] - a[2]) or \
               (m_[1] - a[1]) * (c[1] - m_[1]) < 0 or (m_[2] - a[2]) * (c[2] - m_[2]) < 0:
                simp.append(m_)
        simp.append(pts[-1])
        for a, c in zip(simp, simp[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(c)); t.SetWidth(MM(W))
            t.SetLayer(LL[l]); t.SetNet(netobj); b.Add(t); made += 1
    # pad merkezine baglanti (ilk hucre pad icinde, pad merkezine kisa iz)
    anchor = start_items[-1].GetPosition() if start_items else pad.GetPosition()
    t = pcbnew.PCB_TRACK(b); t.SetStart(anchor); t.SetEnd(P(path[0])); t.SetWidth(MM(W))
    t.SetLayer(LL[path[0][0]]); t.SetNet(netobj); b.Add(t)
    for v in vias:
        vv = pcbnew.PCB_VIA(b); vv.SetPosition(P(v)); vv.SetWidth(MM(VIA_D)); vv.SetDrill(MM(VIA_H))
        vv.SetNet(netobj); vv.SetViaType(pcbnew.VIATYPE_THROUGH); b.Add(vv)
    print('  tracks', made + 1, 'vias', len(vias), [('F' if s[0] == 0 else 'B', len(s[1])) for s in segs])

def near(pt, x, y, tol=0.02):
    return abs(mm(pt.x) - x) < tol and abs(mm(pt.y) - y) < tol

def rip(net, layer, pts):
    # pts: listede uc noktasi olan net izlerini/vialarini sil
    rm = []
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        if t.GetClass() == 'PCB_VIA':
            if layer == 'via' and any(near(t.GetPosition(), x, y) for x, y in pts): rm.append(t)
        elif t.GetLayerName() == layer and any(near(t.GetStart(), x, y) or near(t.GetEnd(), x, y) for x, y in pts):
            if layer == 'B.Cu' and t.GetLength() > pcbnew.FromMM(3): continue   # uzun B.Cu govdesi kalsin
            rm.append(t)
    for t in rm: b.Delete(t)
    print('rip', net, layer, len(rm))

RA, RB = (106, 50, 158, 86), (106, 94, 158, 130)
# U1: GH2_A pad->via F.Cu parcasi + via
rip('/GH2_A', 'F.Cu', [(114.35, 74.75), (113.46, 74.75)]); rip('/GH2_A', 'via', [(114.35, 74.75)])
# U2: GH2_B ve GL2_B pad->via parcalari, vialar, GL2_B kisa B.Cu parcalari
rip('/GH2_B', 'F.Cu', [(114.46, 105.25), (115.91, 105.25)]); rip('/GH2_B', 'via', [(115.91, 105.25)])
rip('/GL2_B', 'F.Cu', [(114.46, 106.25), (114.54, 106.18), (115.33, 106.18)]); rip('/GL2_B', 'via', [(115.33, 106.18)])
rip('/GL2_B', 'B.Cu', [(115.33, 106.18), (115.28, 106.12), (115.28, 105.05), (115.67, 104.66)])

def pad_of(ref, num):
    return [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]

def V(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
def add_trk(net, layer, pts, w):
    out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(xa, ya)); t.SetEnd(V(xb, yb)); t.SetWidth(MM(w))
        t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t); out.append(t)
    return out
def add_via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_H))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(b.FindNet(net)); b.Add(v); return v
def move_end(net, layer, old, new):
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net and t.GetLayerName() == layer:
            if near(t.GetStart(), *old): t.SetStart(V(*new)); return
            if near(t.GetEnd(), *old): t.SetEnd(V(*new)); return
    raise SystemExit('move_end bulunamadi %s %s' % (net, old))

# U1: router
route(pad_of('U1', '23'), '/OUT2_A', RA, 0.20)
route(pad_of('U1', '24'), '/GH2_A', RA, 0.25)
# U2: elle planlanmis fanout
add_trk('/GH2_B', F, [(114.46, 105.25), (114.90, 105.25), (115.30, 104.64)], 0.25)
add_via('/GH2_B', 115.30, 104.64)
move_end('/GH2_B', 'B.Cu', (115.91, 105.25), (115.30, 104.64))
add_trk('/GL2_B', F, [(114.46, 106.25), (116.60, 106.25), (116.60, 104.66)], 0.25)
add_via('/GL2_B', 116.60, 104.66)
move_end('/GL2_B', 'B.Cu', (115.67, 104.66), (116.60, 104.66))
st = add_trk('/OUT2_B', F, [(114.46, 105.75), (114.95, 105.75), (115.35, 105.65)], 0.20)
st.append(add_via('/OUT2_B', 115.35, 105.65))
route(pad_of('U2', '23'), '/OUT2_B', RB, 0.20, start_items=st)

for ref in ('J12', 'J13'):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNetname() == '/GND':
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print('saved', OUT)
