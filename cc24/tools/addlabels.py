# usage: addlabels.py schematic.kicad_sch spec.json
# spec: [{"x":..,"y":..,"o":deg_outward(0=E,90=N,180=W,270=S),"net":"NAME","kind":"label|hier","shape":"input|output|bidirectional|passive","stub":2.54}]
import json, sys, uuid
sch, spec = sys.argv[1], json.load(open(sys.argv[2]))
txt = open(sch, encoding='utf-8').read().rstrip()
assert txt.endswith(')')
out = []
def r(v): return round(v, 4)
for it in spec:
    x, y, o = it['x'], it['y'], int(it['o']) % 360
    stub = it.get('stub', 2.54)
    dx, dy = {0: (stub, 0), 90: (0, -stub), 180: (-stub, 0), 270: (0, stub)}[o]
    ex, ey = r(x + dx), r(y + dy)
    if stub > 0:
        out.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {r(x)} {r(y)}) (xy {ex} {ey})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
    rot = {0: 0, 90: 90, 180: 180, 270: 270}[o]
    if it['kind'] == 'hier':
        just = 'left' if o in (0, 90) else 'right'
        out.append(f'\t(hierarchical_label "{it["net"]}"\n\t\t(shape {it.get("shape","bidirectional")})\n\t\t(at {ex} {ey} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
    else:
        just = 'left bottom' if o in (0, 90) else 'right bottom'
        out.append(f'\t(label "{it["net"]}"\n\t\t(at {ex} {ey} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
txt = txt[:-1].rstrip() + '\n' + '\n'.join(out) + '\n)\n'
open(sch, 'w', encoding='utf-8', newline='\n').write(txt)
print(f'added {len(spec)} items')
