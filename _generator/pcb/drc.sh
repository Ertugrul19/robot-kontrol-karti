K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
python pro.py "${1%.kicad_pcb}.kicad_pro" >/dev/null
"$K" pcb drc --format json --schematic-parity -o $1.json $1 >/dev/null 2>&1 || true
python - $1.json <<'PY'
import json,collections,sys
d=json.load(open(sys.argv[1]))
v=d['violations']; u=d.get('unconnected_items',[])
print('violations',len(v),'unconnected',len(u),'parity',len(d.get('schematic_parity',[])))
print(dict(collections.Counter(x['type'] for x in v)))
for x in u: print('UNCONN', ' / '.join(i['description'][:55]+' @%.1f,%.1f'%(i['pos']['x']-50,i['pos']['y']-50) for i in x['items']))
for x in v:
    if not x['type'].startswith('silk') and x['type'] not in ('lib_footprint_mismatch','lib_footprint_issues'):
        print(x['type'], '|', x['description'][:80], '|', ' / '.join(i['description'][:50]+' @%.1f,%.1f'%(i['pos']['x']-50,i['pos']['y']-50) for i in x['items']))
PY
