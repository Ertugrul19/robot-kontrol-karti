import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
zs = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetAssignedPriority() > 0]
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK': 
        if t.GetClass()=='PCB_VIA':
            for z in zs:
                if z.GetNetname()!=t.GetNetname() and z.Outline().Collide(t.GetPosition(), pcbnew.FromMM(0.3)):
                    print('VIA', t.GetNetname(), 'in', z.GetNetname(), '%.1f,%.1f'%(pcbnew.ToMM(t.GetPosition().x)-50, pcbnew.ToMM(t.GetPosition().y)-50))
        continue
    for z in zs:
        if z.GetLayer() != t.GetLayer() or z.GetNetname() == t.GetNetname(): continue
        seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
        if z.Outline().Collide(seg, t.GetWidth()//2):
            print('TRK', t.GetNetname(), 'x', z.GetNetname(), '%.1f,%.1f -> %.1f,%.1f' % tuple(pcbnew.ToMM(v)-50 for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)), 'locked' if t.IsLocked() else '')
