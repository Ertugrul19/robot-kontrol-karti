import pymupdf, sys
src, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = [float(v) for v in (sys.argv[3:7] if len(sys.argv) > 6 else (48, 48, 182, 132))]
k = 72 / 25.4
d = pymupdf.open(src); p = d[0]
pix = p.get_pixmap(dpi=int(sys.argv[7]) if len(sys.argv) > 7 else 220, clip=pymupdf.Rect(x0 * k, y0 * k, x1 * k, y1 * k))
pix.save(out); print(pix.width, pix.height)
