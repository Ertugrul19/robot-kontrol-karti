# write net classes + design rules into a .kicad_pro (KiCad 10)
import json, sys, copy
p = sys.argv[1]
d = json.load(open(p, encoding='utf-8'))
ns = d.setdefault('net_settings', {})
base = ns['classes'][0]
base.update(clearance=0.15, track_width=0.2)
CLS = {  # name: (width, clearance, nets)
    'PWR': (0.5, 0.2, ['+5V', 'DEVKIT_VIN', '+3V3', '+3V3_ESP', 'VS_PORT', 'BUCK_SW']),
    'VB': (0.4, 0.2, ['VBAT']),
    'DRV': (0.25, 0.15, ['GH1_A', 'GH2_A', 'GL1_A', 'GL2_A', 'GH1_B', 'GH2_B', 'GL1_B', 'GL2_B', 'GATE_SW']),
    'GNDC': (0.25, 0.15, ['GND']),
    'SNS': (0.3, 0.15, ['OUT1_A', 'OUT2_A', 'OUT1_B', 'OUT2_B', 'SP_A', 'SP_B']),
}
ns['classes'] = [base]
pats = []
for i, (n, (w, c, nets)) in enumerate(CLS.items()):
    k = copy.deepcopy(base); k.update(name=n, track_width=w, clearance=c, priority=i)
    ns['classes'].append(k)
    pats += [{'netclass': n, 'pattern': '/' + x} for x in nets]
ns['netclass_patterns'] = pats
r = d['board']['design_settings']['rules']
r.update(min_track_width=0.15, min_copper_edge_clearance=0.3, min_clearance=0.15)
json.dump(d, open(p, 'w', encoding='utf-8'), indent=2)
print('pro ok', len(pats), 'patterns')
