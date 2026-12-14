# Remove the vias KiCad DRC reports as 'via_dangling' (bus terminal vias the router did not need), then refill.
import pcbnew, os, sys, json
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
f=os.path.abspath(sys.argv[1]); d=json.load(open(sys.argv[2],encoding='utf-8'))
pts=[(round(i['pos']['x']*100,3) if i['pos']['x']<10 else round(i['pos']['x'],3), round(i['pos']['y']*100,3) if i['pos']['y']<10 else round(i['pos']['y'],3))
     for v in d['violations'] if v['type']=='via_dangling' for i in v['items']]
b=pcbnew.LoadBoard(f); kill=[]
for v in list(b.GetTracks()):
    if v.Type()==pcbnew.PCB_VIA_T:
        p=v.GetPosition(); x,y=round(pcbnew.ToMM(p.x),3),round(pcbnew.ToMM(p.y),3)
        if any(abs(x-a)<0.01 and abs(y-c)<0.01 for a,c in pts): kill.append(v)
for v in kill: b.Remove(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(f,b); print('removed',len(kill),'of',len(pts))
