import pcbnew, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netparse import load
FPDIR = r'C:\Program Files\KiCad\10.0\share\kicad\footprints'
PROJ = r'C:\Users\ertug\OneDrive\Desktop\KİCAD\robot_kontrol_karti'
def fpload(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(PROJ, lib + '.pretty') if lib == 'robot_kontrol_karti' else os.path.join(FPDIR, lib + '.pretty')
    return pcbnew.FootprintLoad(path, name)
if __name__ == '__main__':
    c, n = load('net.net')
    for f in sorted({v['fp'] for v in c.values()}):
        fp = fpload(f)
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
        ts = lambda v: pcbnew.ToMM(v)
        print(f.split(':')[1], 'crt x %.2f..%.2f y %.2f..%.2f' % (ts(bb.GetLeft()), ts(bb.GetRight()), ts(bb.GetTop()), ts(bb.GetBottom())))
        print('   ', ' '.join('%s(%.2f,%.2f)' % (p.GetNumber(), ts(p.GetPosition().x), ts(p.GetPosition().y)) for p in fp.Pads()))
