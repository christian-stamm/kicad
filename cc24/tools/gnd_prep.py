# Pre-route GND items that the pour cannot reach: QFN EP via-in-pad + stubs from GND pins 3/13/18 to the EP,
# and vias in the ESP32 module centre GND pads. Run on the placed (unrouted) board before DSN export.
import pcbnew, os
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
b=pcbnew.LoadBoard(os.path.abspath('cc24.kicad_pcb'))
gnd=b.FindNet('GND')
def via(pos):
    v=pcbnew.PCB_VIA(b); v.SetPosition(pos); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(gnd); v.SetLocked(True); b.Add(v)
def trk(a,c,w=0.25):
    t=pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd); t.SetLocked(True); b.Add(t)
n=0
for fp in b.GetFootprints():
    if fp.GetValue().startswith('TMC2208'):
        pads={p.GetNumber():p for p in fp.Pads()}
        ep=[p for p in fp.Pads() if p.GetNumber()=='29' and p.GetSize(pcbnew.F_Cu).x>pcbnew.FromMM(2)][0]
        c=ep.GetPosition(); d=pcbnew.FromMM(0.75)
        for dx,dy in [(-d,-d),(d,-d),(-d,d),(d,d)]: via(pcbnew.VECTOR2I(c.x+dx,c.y+dy)); n+=1
        for num in ('3','13','18'):
            p=pads[num].GetPosition()
            # straight into the EP (driver placed at 0 deg: pins 3/18 on the sides, 13 on the bottom)
            trk(p, pcbnew.VECTOR2I(p.x, c.y) if num=='13' else pcbnew.VECTOR2I(c.x, p.y))
    if fp.GetReference()=='U3':
        for p in fp.Pads():
            if p.GetNetname()=='GND' and p.GetSize(pcbnew.F_Cu).x>=pcbnew.FromMM(0.79) and p.GetSize(pcbnew.F_Cu).y>=pcbnew.FromMM(0.79):
                via(p.GetPosition()); n+=1
pcbnew.SaveBoard(os.path.abspath('cc24.kicad_pcb'),b); print('gnd prep vias',n)
