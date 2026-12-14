# JLCPCB BOM + CPL from the board (front-side SMD assembly only; THT motors/bus connectors are hand-soldered)
import pcbnew, csv, os, collections
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
b=pcbnew.LoadBoard(os.path.abspath('cc24.kicad_pcb'))
OX,OY=50.0,30.0
rows=collections.OrderedDict(); cpl=[]; manual=[]
def field(fp,n):
    return fp.GetFieldText(n) if fp.HasField(n) else ''
for fp in sorted(b.GetFootprints(), key=lambda f:(f.GetReference()[0], int(''.join(c for c in f.GetReference() if c.isdigit()) or 0))):
    ref=fp.GetReference(); a=fp.GetAttributes()
    if a & pcbnew.FP_BOARD_ONLY or ref.startswith('H'): continue
    if ref.startswith('TP'): continue           # bare test pads, nothing to place
    lcsc=field(fp,'LCSC'); val=fp.GetValue(); fpn=fp.GetFPID().GetLibItemName().wx_str()
    if fp.IsDNP():
        manual.append((ref,val,'DNP')); continue
    if fp.IsFlipped() or not lcsc:
        manual.append((ref,val,'hand-solder (THT, back side)' if fp.IsFlipped() else 'no LCSC')); continue
    key=(val,fpn,lcsc)
    rows.setdefault(key,[]).append(ref)
    p=fp.GetPosition()
    cpl.append([ref, f'{pcbnew.ToMM(p.x)-OX:.3f}mm', f'{-(pcbnew.ToMM(p.y)-OY):.3f}mm', 'Top', f'{fp.GetOrientationDegrees()%360:.1f}'])
os.makedirs('production',exist_ok=True)
with open('production/cc24_BOM_JLCPCB.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for (val,fpn,lcsc),refs in rows.items(): w.writerow([val,','.join(refs),fpn,lcsc])
with open('production/cc24_CPL_JLCPCB.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation']); w.writerows(cpl)
with open('production/cc24_manual_parts.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['Designator','Value','Note']); w.writerows(manual)
print('bom lines',len(rows),'placements',len(cpl),'manual',len(manual))
