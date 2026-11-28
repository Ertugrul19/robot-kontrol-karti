set -e
KP="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
"$KP" -u build.py test.kicad_pcb; "$KP" -u fill.py test.kicad_pcb
"$K" pcb drc --format json -o drc.json test.kicad_pcb >/dev/null 2>&1 || true
python - <<'PY'
import json,collections
d=json.load(open('drc.json'))
v=d['violations']; print('violations',len(v),'unconnected',len(d.get('unconnected_items',[])))
print(collections.Counter(x['type'] for x in v))
for x in v:
    if not x['type'].startswith('silk') and x['type'] not in ('lib_footprint_mismatch','lib_footprint_issues','via_dangling'):
        print(x['type'], '|', ' / '.join(i['description'][:70] for i in x['items']))
PY
"$K" pcb export pdf --layers F.Cu,F.Silkscreen,Edge.Cuts,F.Courtyard,F.Fab --mode-single -o f.pdf test.kicad_pcb >/dev/null 2>&1 || "$K" pcb export pdf --layers F.Cu,F.Silkscreen,Edge.Cuts,F.Courtyard -o f.pdf test.kicad_pcb
