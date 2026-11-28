# syncfields.py SCH PCB  -> sembol alanlari (LCSC, Not) + in_bom/dnp nitelikleri ayak izlerine (PCB yerinde guncellenir)
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sx, pcbnew

sch = sx.parse(open(sys.argv[1], encoding='utf-8').read())
syms = {}
for s in sx.find(sch, 'symbol'):
    props = {p[1]: p[2] for p in sx.find(s, 'property')}
    ref = props.get('Reference', '')
    if not ref or ref.startswith('#'): continue
    flag = lambda k, d: (sx.find1(s, k) or [k, d])[1] in ('yes', True)
    syms[ref] = dict(props=props, in_bom=flag('in_bom', 'yes'), dnp=flag('dnp', 'no'),
                     on_board=flag('on_board', 'yes'))

b = pcbnew.LoadBoard(sys.argv[2])
nf = na = 0
for fp in b.GetFootprints():
    s = syms.get(fp.GetReference())
    if not s: print('sembolde yok:', fp.GetReference()); continue
    for k in ('LCSC', 'Not'):
        v = s['props'].get(k)
        if v is None: continue
        if not fp.HasField(k) or fp.GetFieldText(k) != v:
            fp.SetField(k, v); nf += 1
            f = fp.GetField(k); f.SetVisible(False); f.SetLayer(pcbnew.F_Fab); f.SetPosition(fp.GetPosition())
    if fp.IsExcludedFromBOM() == s['in_bom']: fp.SetExcludedFromBOM(not s['in_bom']); na += 1
    if fp.IsDNP() != s['dnp']: fp.SetDNP(s['dnp']); na += 1
pcbnew.SaveBoard(sys.argv[2], b)
print('alan', nf, 'nitelik', na)
