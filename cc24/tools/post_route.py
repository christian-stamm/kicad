# Import Freerouting SES, add GND pours on both layers + stitching vias, refill, save.
import pcbnew, os, sys, math
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
# (project file is not loaded: SaveBoard would overwrite its netclasses)
b=pcbnew.LoadBoard(os.path.abspath('cc24.kicad_pcb'))
OX,OY,W,H=50.0,30.0,60.0,240.0
def P(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX+x),pcbnew.FromMM(OY+y))
if len(sys.argv)>1 and sys.argv[1]=='ses':
    assert pcbnew.ImportSpecctraSES(b, os.path.abspath('route/cc24.ses'))
gnd=b.FindNet('GND')
# (via-in-pad / QFN GND stubs are pre-placed by gnd_prep.py before routing)
# remove old GND zones (non rule areas)
for z in list(b.Zones()):
    if not z.GetIsRuleArea() and z.GetNetname()=='GND' and z.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu): b.Remove(z)
for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd); z.SetZoneName('GND_'+('F' if layer==pcbnew.F_Cu else 'B'))
    o=z.Outline(); o.NewOutline()
    for x,y in [(0,0),(W,0),(W,H),(0,H)]: o.Append(P(x,y))
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
filler=pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
# stitching vias on a 6 mm grid where both pours are solid with margin
zs={z.GetLayer():z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()=='GND' and z.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu)}
segs=[(tr.GetStart(),tr.GetEnd(),tr.GetWidth()) for tr in b.GetTracks() if tr.GetNetname()!='GND' and tr.Type()==pcbnew.PCB_TRACE_T]
segs+=[(tr.GetPosition(),tr.GetPosition(),tr.GetWidth(pcbnew.F_Cu)) for tr in b.GetTracks() if tr.GetNetname()!='GND' and tr.Type()==pcbnew.PCB_VIA_T]
pads=[(p.GetPosition(),max(p.GetSize(pcbnew.F_Cu).x,p.GetSize(pcbnew.F_Cu).y)) for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname()!='GND' or p.GetAttribute()!=pcbnew.PAD_ATTRIB_SMD]
pads+=[(tr.GetPosition(),pcbnew.FromMM(0.6)) for tr in b.GetTracks() if tr.Type()==pcbnew.PCB_VIA_T and tr.GetNetname()=='GND']
def dseg(px,py,a,b2):
    ax,ay,bx,by=a.x,a.y,b2.x,b2.y; dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
    u=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L))
    return math.hypot(px-ax-u*dx,py-ay-u*dy)
def clear(x,y):
    c=P(x,y); need=pcbnew.FromMM(0.3+0.25)
    for a,b2,w in segs:
        if dseg(c.x,c.y,a,b2) < need+w/2: return False
    for pp,s in pads:
        if math.hypot(c.x-pp.x,c.y-pp.y) < need+s/2*1.42: return False
    return True
def solid(x,y,r=0.75):
    if not clear(x,y): return False
    for L,z in zs.items():
        poly=z.GetFilledPolysList(L)
        for i in range(8):
            a=2*math.pi*i/8; p=P(x+r*math.cos(a),y+r*math.sin(a))
            if not poly.Contains(p): return False
        if not poly.Contains(P(x,y)): return False
    return True
n=0
y=3.0
while y<H-2:
    x=3.0
    while x<W-2:
        if solid(x,y):
            v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH); b.Add(v); n+=1
        x+=6.0
    y+=6.0
filler.Fill(b.Zones())
# one extra via per isolated pour island on either layer (where the other layer is also solid)
def addvia(x,y):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(gnd); b.Add(v)
    pads.append((P(x,y),pcbnew.FromMM(0.6)))
for L,z in zs.items():
    polys=z.GetFilledPolysList(L)
    for k in range(polys.OutlineCount()):
        bb=polys.Outline(k).BBox()
        x0,y0=pcbnew.ToMM(bb.GetLeft())-OX,pcbnew.ToMM(bb.GetTop())-OY
        x1,y1=pcbnew.ToMM(bb.GetRight())-OX,pcbnew.ToMM(bb.GetBottom())-OY
        if (x1-x0)*(y1-y0)>400: continue   # big areas are covered by the grid
        done=False; yy=y0+0.5
        while yy<y1 and not done:
            xx=x0+0.5
            while xx<x1 and not done:
                if polys.Outline(k).PointInside(P(xx,yy)) and solid(xx,yy,0.7): addvia(xx,yy); n+=1; done=True
                xx+=0.5
            yy+=0.5
filler.Fill(b.Zones())
pcbnew.SaveBoard(os.path.abspath('cc24.kicad_pcb'),b)
print('stitching vias',n,'tracks',len(b.GetTracks()))
