#!/bin/sh
S="C:/Users/Chris/AppData/Local/Temp/claude/ed9bfe9e466c26a8/78d4cb8d-5d3f-4c79-8091-33a2c2177a86/scratchpad"
cd "/d/OneDrive/Dokumente/KiCad/10.0/projects/cc24"
"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb drc --format json --severity-all ${REFILL:+--refill-zones} --schematic-parity -o "$S/drc.json" cc24.kicad_pcb >/dev/null 2>&1
"/c/Program Files/KiCad/10.0/bin/python.exe" - "$S/drc.json" "$1" <<'PY'
import json,sys,collections
d=json.load(open(sys.argv[1],encoding='utf-8'))
c=collections.Counter()
ex=collections.defaultdict(list)
for sec in ('violations','unconnected_items','schematic_parity'):
    for v in d.get(sec,[]):
        k=(sec,v['severity'],v['type']); c[k]+=1
        if len(ex[k])<int(sys.argv[2] or 3): ex[k].append(v['description']+' | '+' ; '.join(i['description'] for i in v['items']))
for k,n in sorted(c.items()): 
    print(n,k)
    for e in ex[k]: print('    ',e[:220])
PY
