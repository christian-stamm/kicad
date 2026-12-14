# Hand-drawn STEP/DIR bus (locked tracks): F.Cu escape from each driver -> via -> B.Cu nested L-turn ->
# vertical lane in the central corridor (0.6 mm pitch, 45 deg chamfers) -> staggered terminal via near the MCU.
# Freerouting only connects the terminal vias to the ESP32 pins afterwards.
import pcbnew, os
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
b=pcbnew.LoadBoard(os.path.abspath('cc24.kicad_pcb'))
OX,OY=50.0,30.0
def P(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX+x),pcbnew.FromMM(OY+y))
W=0.2; CH=0.6
def net(n): return b.FindNet(n)
def seg(a,c,n,layer):
    t=pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(pcbnew.FromMM(W)); t.SetLayer(layer); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
def via(x,y,n):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(net(n)); v.SetLocked(True); b.Add(v)
def path(pts,n,layer):
    # orthogonal polyline -> 45 deg chamfered corners
    out=[pts[0]]
    for i in range(1,len(pts)-1):
        (x0,y0),(x1,y1),(x2,y2)=pts[i-1],pts[i],pts[i+1]
        d1=(x1-x0,y1-y0); d2=(x2-x1,y2-y1)
        l1=max(abs(d1[0]),abs(d1[1])); l2=max(abs(d2[0]),abs(d2[1]))
        c=min(CH,l1/2,l2/2)
        out.append((x1-d1[0]/l1*c, y1-d1[1]/l1*c)); out.append((x1+d2[0]/l2*c, y1+d2[1]/l2*c))
    out.append(pts[-1])
    for a,c in zip(out,out[1:]):
        if abs(a[0]-c[0])>1e-6 or abs(a[1]-c[1])>1e-6: seg(a,c,n,layer)
SH=[20.0,120.0,220.0]; XA,XB=10.5,42.0; PADX=2.375
L0=32.0; PITCH=0.6
lanes={1:{'STEP_A':0,'DIR_A':1,'DIR_B':2,'STEP_B':3},
       2:{'STEP_A':0,'DIR_A':1,'DIR_B':6,'STEP_B':7},
       3:{'STEP_A':2,'DIR_A':3,'DIR_B':4,'STEP_B':5}}
TERM={1:76.0, 2:101.0, 3:101.0}          # lanes of clock 1 run down to Y~76, clocks 2/3 up to Y~101
for k,Y in enumerate(SH,1):
    up = k>1                             # clocks 2/3 feed the bus upwards, clock 1 downwards
    s = -1 if up else 1                  # direction of the nested turns (towards the MCU)
    for sig,(px,py,vx,turn) in {
        'STEP_A':(XA+PADX, Y+1.0, 15.2, 5.0), 'DIR_A':(XA+PADX, Y-0.5, 16.2, 4.5),
        'STEP_B':(XB-PADX, Y-1.0, 38.0, 5.0), 'DIR_B':(XB-PADX, Y+0.5, 37.0, 4.0)}.items():
        n=f'/C{k}_{sig}'; lx=L0+PITCH*lanes[k][sig]
        seg((px,py),(vx,py),n,pcbnew.F_Cu)                 # escape on F.Cu
        via(vx,py,n)
        ty=TERM[k]+PITCH*1.4*lanes[k][sig]
        path([(vx,py),(vx,Y+s*turn),(lx,Y+s*turn),(lx,ty)],n,pcbnew.B_Cu)
        via(lx,ty,n)
pcbnew.SaveBoard(os.path.abspath('cc24.kicad_pcb'),b); print('bus drawn')
