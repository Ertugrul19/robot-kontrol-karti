# silk.py IN.kicad_pcb OUT.kicad_pcb
# Referans yazilarini cakismasiz yerlere tasir; sigmayanlari gizler. DevKit cercevesini kenardan iceri alir.
import pcbnew, sys, math
import numpy as np
from PIL import Image, ImageDraw

IN, OUT = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(IN)
mm, MM = pcbnew.ToMM, pcbnew.FromMM
FS, FM, FC = pcbnew.F_SilkS, pcbnew.F_Mask, pcbnew.F_CrtYd
RES = 0.05
SIL_GAP, PAD_GAP, EDGE_GAP = 0.12, 0.12, 0.5
SIZES = [(1.0, 0.15), (0.9, 0.14), (0.8, 0.13)]

e = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = mm(e.GetLeft()), mm(e.GetTop()), mm(e.GetRight()), mm(e.GetBottom())
NX, NY = int((X1 - X0) / RES) + 2, int((Y1 - Y0) / RES) + 2

# --- 1) DevKit cercevesi: kenara degen alt cizgi + yan cizgileri iceri al ---
fp = b.FindFootprintByReference('U5')
lim = MM(Y1 - 0.6)
for g in fp.GraphicalItems():
    if g.GetLayer() != FS or g.GetClass() != 'PCB_SHAPE': continue
    s, t = g.GetStart(), g.GetEnd()
    if s.y > lim: s.y = lim
    if t.y > lim: t.y = lim
    g.SetStart(s); g.SetEnd(t)

def raster(polys_list):
    im = Image.new('1', (NX, NY), 0); d = ImageDraw.Draw(im)
    for ps in polys_list:
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            pts = [((mm(o.CPoint(k).x) - X0) / RES, (mm(o.CPoint(k).y) - Y0) / RES) for k in range(o.PointCount())]
            if len(pts) > 2: d.polygon(pts, fill=1)
    return np.array(im, dtype=bool)

def shape(item, layer, inf):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, MM(inf), MM(0.01), pcbnew.ERROR_OUTSIDE)
    return ps

# --- 2) engeller ---
silk_p, pad_p, crt = [], [], {}
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if g.GetLayer() == FS: silk_p.append(shape(g, FS, SIL_GAP))
    for p in f.Pads():
        for L in (pcbnew.F_Cu, FM):
            if p.IsOnLayer(L): pad_p.append(shape(p, L, PAD_GAP)); break
        if p.HasHole():
            hs = pcbnew.SHAPE_POLY_SET(); p.TransformHoleToPolygon(hs, MM(PAD_GAP), MM(0.01), pcbnew.ERROR_OUTSIDE); pad_p.append(hs)
    cps = f.GetCourtyard(FC)
    crt[f.GetReference()] = cps
for d in b.GetDrawings():
    if d.GetLayer() == FS: silk_p.append(shape(d, FS, SIL_GAP))
# vialar da silk'i bozar (maskeli olsalar da cirkin) -> engel
VIA_OBS = '--via' in sys.argv
for t in b.GetTracks():
    if VIA_OBS and t.GetClass() == 'PCB_VIA': pad_p.append(shape(t, pcbnew.F_Cu, 0.05))
# ref/value disindaki ayak izi silk yazilari pedin ustundeyse gizle (orn. D5 '(1)')
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if g.GetClass() == 'PCB_TEXT' and g.GetLayer() == FS:
            tb = shape(g, FS, 0)
            for p in b.GetPads():
                if p.GetParentFootprint() is not f and p.IsOnLayer(pcbnew.F_Cu) and tb.Collide(p.GetEffectivePolygon(pcbnew.F_Cu, pcbnew.ERROR_OUTSIDE).Outline(0)):
                    g.SetLayer(pcbnew.F_Fab); print('fp text -> F.Fab', f.GetReference(), g.GetText()); break

SILK = raster(silk_p)
PADS = raster(pad_p)
ys, xs = np.mgrid[0:NY, 0:NX]
OUTB = (xs * RES < EDGE_GAP) | (ys * RES < EDGE_GAP) | (xs * RES > X1 - X0 - EDGE_GAP) | (ys * RES > Y1 - Y0 - EDGE_GAP)
HARD = SILK | PADS | OUTB
CRT_ALL = raster([c for c in crt.values()])

def box_cells(bb):
    i0 = int((mm(bb.GetLeft()) - X0) / RES); i1 = int(math.ceil((mm(bb.GetRight()) - X0) / RES))
    j0 = int((mm(bb.GetTop()) - Y0) / RES); j1 = int(math.ceil((mm(bb.GetBottom()) - Y0) / RES))
    return j0, j1, i0, i1

placed, hidden = 0, []
fps = sorted(b.GetFootprints(), key=lambda f: -f.GetBoundingBox(False).GetArea())
for f in fps:
    ref = f.Reference(); name = f.GetReference()
    if name.startswith('H'):                 # montaj delikleri: yazi gerekmez
        ref.SetVisible(False); hidden.append(name); continue
    own = raster([crt[name]]) if crt[name].OutlineCount() else np.zeros_like(SILK)
    other = CRT_ALL & ~own
    fb = f.GetBoundingBox(False)
    cx, cy = mm(fb.GetCenter().x), mm(fb.GetCenter().y)
    L, T, R, Bt = mm(fb.GetLeft()), mm(fb.GetTop()), mm(fb.GetRight()), mm(fb.GetBottom())
    best = None
    for si, (h, th) in enumerate(SIZES):
        for ang in (0, 90):
            ref.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h))); ref.SetTextThickness(MM(th))
            ref.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
            ref.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); ref.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            ref.SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy)))
            bb0 = ref.GetBoundingBox(); w, hh = mm(bb0.GetWidth()), mm(bb0.GetHeight())
            cands = []
            for gap in (0.1, 0.3, 0.6, 1.0):
                for sh in (0, -0.3, 0.3, -0.6, 0.6):
                    cands += [(cx + sh * (R - L), T - gap - hh / 2), (cx + sh * (R - L), Bt + gap + hh / 2),
                              (L - gap - w / 2, cy + sh * (Bt - T)), (R + gap + w / 2, cy + sh * (Bt - T))]
            cands.append((cx, cy))                  # govdenin ustu (son care)
            for (px, py) in cands:
                ref.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
                j0, j1, i0, i1 = box_cells(ref.GetBoundingBox())
                if j0 < 0 or i0 < 0 or j1 >= NY or i1 >= NX: continue
                if HARD[j0:j1, i0:i1].any(): continue
                cost = math.hypot(px - cx, py - cy) + si * 2.0 + (0.5 if ang else 0)
                cost += other[j0:j1, i0:i1].mean() * 20 + own[j0:j1, i0:i1].mean() * 3
                if best is None or cost < best[0]: best = (cost, h, th, ang, px, py)
    if best is None:
        ref.SetVisible(False); hidden.append(name); continue
    _, h, th, ang, px, py = best
    ref.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h))); ref.SetTextThickness(MM(th))
    ref.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); ref.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
    ref.SetVisible(True)
    j0, j1, i0, i1 = box_cells(ref.GetBoundingBox())
    g0 = int(SIL_GAP / RES)
    HARD[max(j0 - g0, 0):j1 + g0, max(i0 - g0, 0):i1 + g0] = True
    placed += 1

pcbnew.SaveBoard(OUT, b)
print('placed', placed, 'hidden', len(hidden), hidden)
