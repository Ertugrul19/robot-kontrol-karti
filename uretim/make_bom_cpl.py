# make_bom_cpl.py BOARD  (KiCad python ile)  -> JLC BOM + CPL + elle lehim listesi
# LCSC: once ayak izindeki 'LCSC' alani (semadan), yoksa lcsc_map.json (pasifler)
import pcbnew, csv, sys, os, json
from collections import defaultdict

here = os.path.dirname(os.path.abspath(__file__))
b = pcbnew.LoadBoard(sys.argv[1])
MAP = {k: (v or {}).get('lcsc', '') for k, v in json.load(open(os.path.join(here, 'lcsc_map.json'), encoding='utf-8')).items()}
# JLC onizlemesinde kontrol edilip gerekirse doldurulacak (asilionboard'daki gibi)
ROT_FIX = {}

skey = lambda r: (''.join(c for c in r if c.isalpha()), int(''.join(c for c in r if c.isdigit()) or 0))
bom = defaultdict(lambda: ['', [], '']); cpl = []; hand = []; nolcsc = []
for f in b.GetFootprints():
    ref = f.GetReference()
    if ref.startswith('H') or f.IsExcludedFromBOM(): continue
    if f.IsDNP(): continue
    fpn = f.GetFPIDAsString().split(':')[1]
    val = f.GetValue()
    lcsc = (f.GetFieldText('LCSC') if f.HasField('LCSC') else '') or MAP.get(val + '|' + fpn, '')
    tht = bool(f.GetAttributes() & pcbnew.FP_THROUGH_HOLE)
    if not lcsc or (tht and ref not in ('J1', 'SW1', 'RV1', 'SW2')):
        # THT parcalar (DevKit, header, klemens, elko, buzzer) elle lehimlenecek
        hand.append([ref, val, fpn, lcsc]); continue
    row = bom[lcsc]; row[0] = row[0] or val; row[1].append(ref); row[2] = fpn
    x, y = pcbnew.ToMM(f.GetPosition().x), pcbnew.ToMM(f.GetPosition().y)
    rot = (f.GetOrientationDegrees() + ROT_FIX.get(ref, 0)) % 360
    cpl.append([ref, f'{x:.4f}mm', f'{-y:.4f}mm', 'Bottom' if f.IsFlipped() else 'Top', f'{rot:.1f}'])

with open(os.path.join(here, 'robot_kontrol_karti_BOM_JLC.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for lcsc, (v, refs, fpn) in sorted(bom.items(), key=lambda kv: skey(sorted(kv[1][1], key=skey)[0])):
        w.writerow([v.replace('µ', 'u'), ','.join(sorted(refs, key=skey)), fpn, lcsc])
with open(os.path.join(here, 'robot_kontrol_karti_CPL_JLC.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for r in sorted(cpl, key=lambda r: skey(r[0])): w.writerow(r)
with open(os.path.join(here, 'elle_lehimlenecek.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh, delimiter=';'); w.writerow(['Ref', 'Deger', 'Kilif', 'LCSC (varsa)'])
    for r in sorted(hand, key=lambda r: skey(r[0])): w.writerow(r)
print(len(bom), 'BOM kalemi,', len(cpl), 'dizgi parcasi,', len(hand), 'elle lehim')
print('LCSC:', ' '.join(sorted(bom)))
