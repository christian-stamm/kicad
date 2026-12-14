# Trim lane tails left dangling after removing unused terminal vias: cut each dangling track back to the
# farthest point where another same-net item touches it.
import pcbnew, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
f=os.path.abspath(sys.argv[1]); b=pcbnew.LoadBoard(f)
tr=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
vias=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
def touched(t,p):
    for o in tr:
        if o is t or o.GetNetCode()!=t.GetNetCode() or o.GetLayer()!=t.GetLayer(): continue
        if o.GetStart()==p or o.GetEnd()==p: return True
    for v in vias:
        if v.GetNetCode()==t.GetNetCode() and v.GetPosition()==p: return True
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetCode()==t.GetNetCode() and pad.GetPosition()==p: return True
    return False
n=0
ONLY=set(sys.argv[2:])
for t in tr:
    if ONLY and t.GetNetname() not in ONLY: continue
    for end in ('S','E'):
        p=t.GetStart() if end=='S' else t.GetEnd(); q=t.GetEnd() if end=='S' else t.GetStart()
        if touched(t,p): continue
        # points on this segment where other same-net items attach
        cands=[]
        for o in tr+vias:
            if o is t or o.GetNetCode()!=t.GetNetCode(): continue
            pts=[o.GetPosition()] if o.Type()==pcbnew.PCB_VIA_T else ([o.GetStart(),o.GetEnd()] if o.GetLayer()==t.GetLayer() else [])
            for c in pts:
                if c!=q and t.HitTest(c,pcbnew.FromMM(0.02)): cands.append(c)
        if cands:
            c=min(cands,key=lambda c:(c.x-q.x)**2+(c.y-q.y)**2) if False else max(cands,key=lambda c:(c.x-q.x)**2+(c.y-q.y)**2)
            (t.SetStart if end=='S' else t.SetEnd)(c); n+=1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(f,b); print('trimmed',n)
