import pcbnew, sys, shutil
shutil.copy(sys.argv[1], sys.argv[3])
b = pcbnew.LoadBoard(sys.argv[3])
print(pcbnew.ImportSpecctraSES(b, sys.argv[2]))
# drop the zone-hatch helper wires (1.0 mm, horizontal, F.Cu) that came back from the router
hatch = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.F_Cu
         and t.GetWidth() == pcbnew.FromMM(1.0) and t.GetStart().y == t.GetEnd().y]
for t in hatch:
    b.Remove(t)
print('hatch removed', len(hatch))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[3], b)
print(len(b.GetTracks()))
