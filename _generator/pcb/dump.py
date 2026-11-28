import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
refs = sys.argv[2].split(',')
for r in refs:
    fp = b.FindFootprintByReference(r)
    print(r, fp.GetValue(), fp.GetFPID().GetLibItemName(), 'pos %.2f,%.2f rot %d' % (pcbnew.ToMM(fp.GetPosition().x)-50, pcbnew.ToMM(fp.GetPosition().y)-50, fp.GetOrientationDegrees()))
    for p in fp.Pads():
        q = p.GetPosition()
        print('   %s %-10s (%.2f,%.2f)' % (p.GetNumber(), p.GetNetname(), pcbnew.ToMM(q.x)-50, pcbnew.ToMM(q.y)-50))
