import pcbnew, re, sys, json
PRJ="D:/OneDrive/Dokumente/KiCad/10.0/projects/cc24/"
NET=sys.argv[1]
LAYERS=int(sys.argv[3]) if len(sys.argv)>3 else 2
SYSFP="C:/Program Files/KiCad/10.0/share/kicad/footprints/"
OX,OY=50.0,30.0          # board origin on the page
W,H=60.0,240.0
def P(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX+x),pcbnew.FromMM(OY+y))
t=open(NET,encoding='utf-8').read()
# ---- parse components
comps={}
for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)(.*?)\(tstamps "([^"]+)"\)\s*\(units',t,re.S):
    ref,body,ts=m.group(1),m.group(2),m.group(3)
    fp=re.search(r'\(footprint "([^"]+)"\)',body).group(1)
    val=re.search(r'\(value "([^"]*)"\)',body).group(1)
    sp=re.search(r'\(sheetpath\s*\(names "([^"]*)"\)\s*\(tstamps "([^"]*)"\)',body)
    props=dict(re.findall(r'\(property\s*\(name "([^"]+)"\)\s*\(value "([^"]*)"\)',body))
    desc=re.search(r'\(description "([^"]*)"\)',body)
    dsm=re.search(r'\(name "Datasheet"\) "([^"]*)"',body)
    comps[ref]=dict(ds=dsm.group(1) if dsm else '',desc=desc.group(1) if desc else '',fp=fp,val=val,uuid=ts,sheet=sp.group(1),sheetts=sp.group(2),props=props,dnp='(property\n\t\t\t\t(name "dnp")' in body)
# ---- parse nets
nets={}
tt=t[t.index('(nets'):]
for b in tt.split('(net\n')[1:]:
    name=re.search(r'\(name "([^"]*)"',b).group(1)
    for r,p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)',b): nets[(r,p)]=name
board=pcbnew.CreateEmptyBoard() if hasattr(pcbnew,'CreateEmptyBoard') else pcbnew.BOARD()
board.SetCopperLayerCount(LAYERS)
if LAYERS==4:
    board.SetLayerType(pcbnew.In1_Cu,pcbnew.LT_POWER); board.SetLayerType(pcbnew.In2_Cu,pcbnew.LT_POWER)
    board.SetLayerName(pcbnew.In1_Cu,'In1.Cu'); board.SetLayerName(pcbnew.In2_Cu,'In2.Cu')
ds=board.GetDesignSettings()
netobjs={}
for n in sorted(set(nets.values())):
    ni=pcbnew.NETINFO_ITEM(board,n); board.Add(ni); netobjs[n]=ni
# ---- placement table: ref -> (x,y,rot,side)  (board coords, top view, mm)
place={}
SH=[20.0,120.0,220.0]
# clock sheet symbols by uuid -> (dx,dy,rot) relative to driver centre ('A'/'B') or clock
clk_uuid={
 '2b561722-8edc-4b53-af48-5e422b7f4f5b':('UA',),'a3f9ce20-21a9-4093-ae15-7317273a669c':('UB',),
 '62d6bfc9-8df3-428b-8f23-a5e68da5bf09':('M',),
 # A side passives
 '6c7a92bb-163b-4fe3-b44e-ce77e5541965':('A',-4.6,3.8,90), 'f919e56e-d8ed-434d-8170-71d1be390844':('A',-4.6,1.4,90),
 'a7ea5bcb-9e5f-4459-9410-17b1b34c3c08':('A',4.6,3.2,90),  'ffc6e798-a07b-4d65-a65c-160eb71ad01e':('A',4.6,-4.4,90),
 '3535ba00-3655-4265-9e8a-4cb722e01ef1':('A',6.4,-4.4,90),   '791dc2da-3adc-4c0e-8db9-21e874dd5746':('A',-3.0,5.6,0),
 '701a5116-9642-4417-86f7-6f99eb5ee933':('A',-3.0,7.4,0), 'fbf58af4-139d-4b69-a8ba-445c7f2bff69':('A',2.0,5.6,0),
 '44c9e7f0-e660-43f6-bdf5-ce8e4b674932':('A',2.2,-5.6,90),'05ff0eca-ad09-41b4-943d-41c325b614c2':('A',-2.2,-5.6,90),
 # B side
 '422422ab-e28b-4d89-9d70-ca43c5488cdd':('B',-4.6,3.8,90), '565faf49-f1f7-493e-bd36-5978e5fe7cab':('B',-4.6,1.4,90),
 '666fc9e4-4d4a-40ec-b684-f56febaf2c52':('B',4.6,3.2,90),  '061dd0f5-4269-4e0b-9993-acdb44cc40f6':('B',4.6,-4.4,90),
 '5a7b675a-6f3f-440f-a443-18944492230f':('B',6.4,-4.4,90),   '72c602e4-c37f-4dc7-af48-f15ce4ef5a72':('B',-3.0,5.6,0),
 'eacb4358-aea9-4e87-83a9-d06d5eb2c00c':('B',-3.0,7.4,0), 'b53b119f-8bc8-4051-b7f4-d4be9b883bb0':('B',2.0,5.6,0),
 'e8460aca-7f0a-4bf6-8390-93eaf9aaa1d6':('B',2.2,-5.6,90),'66d2691c-a944-49a1-9036-dd2840c78294':('B',-2.2,-5.6,90),
 # VREF divider
 '6b49aecf-56dd-4804-8692-139f882cf0bb':('C',28.5,-3.0,0),'a400f11a-7f02-4af6-9c57-1da808f0a315':('C',28.5,-1.0,0),
 '558e719d-42ce-44a4-b8c9-211f4209700a':('C',28.5,1.0,0),
}
DRV={'A':(10.5,0.0),'B':(42.0,0.0)}
for ref,c in comps.items():
    if c['sheet'].startswith('/Clock'):
        k=int(c['sheet'][6])-1; Y=SH[k]; e=clk_uuid[c['uuid']]
        if e[0]=='UA': place[ref]=(DRV['A'][0],Y,0,'F')
        elif e[0]=='UB': place[ref]=(DRV['B'][0],Y,180,'F')   # B block = A block rotated 180 deg: STEP/DIR face the central bus
        elif e[0]=='M': place[ref]=(20.0,Y,0,'B')
        elif e[0]=='C': place[ref]=(e[1],Y+e[2],e[3],'F')
        elif e[0]=='A': place[ref]=(DRV['A'][0]+e[1],Y+e[2],e[3],'F')
        else: place[ref]=(DRV['B'][0]-e[1],Y-e[2],(e[3]+180)%360,'F')
# fixed parts (zone 1: Y 37..103)
place.update({
 'U3':(49.5,88.0,270,'F'),          # ESP32-C6 module, antenna towards +X edge
 'C6':(40.0,82.0,0,'F'),'C7':(40.0,84.0,0,'F'),
 'R4':(36.0,80.0,0,'F'),'C8':(36.0,82.0,0,'F'),'SW1':(30.0,97.0,0,'F'),
 'R5':(36.0,86.0,0,'F'),'SW2':(39.0,97.0,0,'F'),'R6':(36.0,88.0,0,'F'),
 'R7':(36.0,90.0,0,'F'),'R8':(36.0,92.0,0,'F'),'D2':(32.5,91.0,0,'F'),'R9':(40.0,90.0,0,'F'),
 # power / USB, USB-C at right edge facing +X
 'J1':(56.1,52.0,90,'F'),'U1':(48.0,52.0,0,'F'),'R1':(48.0,47.5,0,'F'),'R2':(48.0,56.5,0,'F'),
 'C5':(44.0,47.5,0,'F'),'D1':(40.0,52.0,0,'F'),'F1':(24.0,45.0,0,'F'),'Q1':(30.0,45.0,0,'F'),
 'R3':(34.0,48.5,0,'F'),'C1':(30.0,52.0,0,'F'),'C2':(25.0,52.0,0,'F'),'U2':(25.0,57.0,0,'F'),
 'C3':(25.0,61.5,0,'F'),'C4':(28.5,61.5,0,'F'),
 # bus: connectors on the back at the left edge, one per short end
 'J2':(2.93,3.5,270,'B'),'J3':(2.93,212.0,270,'B'),
 'R10':(13.0,40.0,0,'F'),'R11':(13.0,42.0,0,'F'),'R12':(13.0,200.0,0,'F'),
 'R13':(40.0,106.5,0,'F'),'R14':(42.0,106.5,0,'F'),
 'TP1':(56.0,182.0,0,'F'),'TP2':(56.0,186.0,0,'F'),'TP3':(56.0,190.0,0,'F'),'TP4':(56.0,194.0,0,'F'),'TP5':(56.0,198.0,0,'F'),'TP6':(56.0,202.0,0,'F'),'TP7':(56.0,206.0,0,'F'),
})
missing=[r for r in comps if r not in place]
assert not missing, missing
for ref,c in comps.items():
    lib,name=c['fp'].split(':')
    path=(PRJ+'cc24.pretty') if lib=='cc24' else SYSFP+lib+'.pretty'
    fp=pcbnew.FootprintLoad(path,name)
    assert fp, c['fp']
    fp.SetFPID(pcbnew.LIB_ID(lib,name))
    fp.SetReference(ref); fp.SetValue(c['val'])
    fp.SetPath(pcbnew.KIID_PATH(c['sheetts']+c['uuid']))
    fp.SetSheetname(c['sheet']); 
    for k in ('LCSC','MPN','Alt_LCSC','Note'):
        if k in c['props']: 
            fp.SetField(k,c['props'][k]); fld=fp.GetField(k); fld.SetVisible(False); fld.SetLayer(pcbnew.F_Fab)
    if c['desc']: fp.SetField('Description',c['desc']); fp.GetField('Description').SetVisible(False); fp.GetField('Description').SetLayer(pcbnew.F_Fab)
    if c['ds']: fp.SetField('Datasheet',c['ds']); fp.GetField('Datasheet').SetVisible(False); fp.GetField('Datasheet').SetLayer(pcbnew.F_Fab)
    if c['dnp']: fp.SetDNP(True)
    if (ref[0] in 'RCD' and ref!='D1') or ref in ('Q1','F1') or (ref[0]=='U' and ref not in ('U1','U2','U3')) or ref.startswith('TP'):
        rf=fp.Reference(); rf.SetLayer(pcbnew.F_Fab); rf.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.5),pcbnew.FromMM(0.5))); rf.SetTextThickness(pcbnew.FromMM(0.08)); rf.SetPosition(fp.GetPosition())
    board.Add(fp)
    x,y,rot,side=place[ref]
    fp.SetPosition(P(x,y))
    if side=='B': fp.Flip(P(x,y),pcbnew.FLIP_DIRECTION_LEFT_RIGHT if hasattr(pcbnew,'FLIP_DIRECTION_LEFT_RIGHT') else False)
    fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        n=nets.get((ref,pad.GetNumber()))
        if n: pad.SetNet(netobjs[n])
# ---- inner planes (4-layer variant): In1 = GND, In2 = +5V
def plane(layer,net):
    z=pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(netobjs[net]); z.SetZoneName(net+'_plane')
    o=z.Outline(); o.NewOutline()
    for x,y in [(0,0),(W,0),(W,H),(0,H)]: o.Append(P(x,y))
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    board.Add(z)
if LAYERS==4:
    plane(pcbnew.In1_Cu,'GND'); plane(pcbnew.In2_Cu,'+5V')
# ---- silkscreen
def txt(s,x,y,size=1.0,layer=pcbnew.F_SilkS,rot=0,bold=False,just=0):
    tx=pcbnew.PCB_TEXT(board); tx.SetText(s); tx.SetPosition(P(x,y)); tx.SetLayer(layer)
    tx.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size),pcbnew.FromMM(size))); tx.SetTextThickness(pcbnew.FromMM(size*(0.2 if bold else 0.15)))
    tx.SetTextAngleDegrees(rot)
    if layer in (pcbnew.B_SilkS,): tx.SetMirrored(True)
    if just: tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just<0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(tx)
txt('CC24 Clock Board',31.0,170.0,2.0,bold=True,rot=90)
txt('3x clock - ESP32-C6 + 6x TMC2208',34.5,170.0,1.0,rot=90)
txt('rev 0.1  2026-12-13',37.0,170.0,1.0,rot=90)
for k,Y in enumerate([20.0,120.0,220.0]):
    txt(str(k+1),26.0,Y+8.0,2.5,bold=True); txt(str(k+1),26.0,Y+8.0,2.5,layer=pcbnew.B_SilkS,bold=True)
    txt('A',10.5,Y-8.8,0.8); txt('B',42.0,Y-8.8,0.8)
txt('USB',53.0,45.5,1.0); txt('RST',30.0,101.6,1.0); txt('BOOT',39.0,101.6,1.0)
txt('LED',29.6,91.0,0.8)
for i,s in enumerate(['5V','3V3','GND','SDA','SCL','SYNI','SYNO']): txt(s,54.0,182.0+4*i,0.8,just=1)
txt('TEST',56.0,179.0,0.8)
# bus connector pin labels on the back (connectors sit on B.Cu)
for y0,arrow,ay in ((3.5,'IN',22.4),(212.0,'OUT',207.8)):
    for i,s in enumerate(['5V','5V','GND','GND','SDA','SCL','SYNC']): txt(s,4.9,y0+2.5*i,0.8,rot=90)
    txt(arrow,3.6,ay,1.0,bold=True); txt(arrow,3.6,ay,1.0,layer=pcbnew.B_SilkS,bold=True)
txt('CC24 Clock Board rev 0.1',31.0,170.0,1.5,layer=pcbnew.B_SilkS,rot=90)
# ---- outline with 2 mm corner radius
def seg(a,b):
    s=pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
def arc(c,st,mid,en):
    s=pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*st),P(*mid),P(*en)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
r=2.0; k=r*(1-0.70710678)
seg((r,0),(W-r,0)); seg((W,r),(W,H-r)); seg((W-r,H),(r,H)); seg((0,H-r),(0,r))
arc(None,(W-r,0),(W-k,k),(W,r)); arc(None,(W,H-r),(W-k,H-k),(W-r,H)); arc(None,(r,H),(k,H-k),(0,H-r)); arc(None,(0,r),(k,k),(r,0))
HOLES=[(9.5,70),(50,70),(9.5,170),(50,170),(3.6,236.4),(56.4,3.6)]
# ---- mounting holes M3 (6 mm keepout = 6.4 mm pad-less hole, courtyard r=3)
for i,(x,y) in enumerate(HOLES):
    fp=pcbnew.FootprintLoad(SYSFP+'MountingHole.pretty','MountingHole_3.2mm_M3')
    fp.SetReference(f'H{i+1}'); fp.SetValue('M3'); fp.SetPosition(P(x,y)); 
    fp.SetAttributes(fp.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES|pcbnew.FP_BOARD_ONLY)
    board.Add(fp)
# ---- 6 mm copper keepouts around holes (both layers)
import math
for (x,y) in HOLES:
    z=pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    o=z.Outline(); o.NewOutline()
    for i in range(24): a=2*math.pi*i/24; o.Append(P(x+3.0*math.cos(a),y+3.0*math.sin(a)))
    z.SetZoneName('hole_keepout'); board.Add(z)
# ---- pre-routed 5V_BUS pass-through on B.Cu (1.5 mm) J2 -> J3
def trk(a,b,net,w=1.5,layer=pcbnew.B_Cu):
    tr=pcbnew.PCB_TRACK(board); tr.SetStart(P(*a)); tr.SetEnd(P(*b)); tr.SetWidth(pcbnew.FromMM(w)); tr.SetLayer(layer); tr.SetNet(netobjs[net]); tr.SetLocked(True); board.Add(tr)
for a,b in [((2.93,3.5),(2.93,6.0)),((2.93,6.0),(5.5,6.0)),((5.5,6.0),(5.5,214.5)),((5.5,214.5),(2.93,214.5)),((2.93,214.5),(2.93,212.0))]: trk(a,b,'/5V_BUS')
# ---- rules (JLCPCB 2-layer standard)
ds.m_TrackMinWidth=pcbnew.FromMM(0.15); ds.m_ViasMinSize=pcbnew.FromMM(0.45); ds.m_MinThroughDrill=pcbnew.FromMM(0.3)
ds.m_CopperEdgeClearance=pcbnew.FromMM(0.3); ds.m_HoleClearance=pcbnew.FromMM(0.25)
# ---- net classes (written to cc24.kicad_pro on save)
ds.m_MinClearance=pcbnew.FromMM(0.15)
ns=ds.m_NetSettings
dflt=ns.GetDefaultNetclass(); dflt.SetClearance(pcbnew.FromMM(0.15)); dflt.SetTrackWidth(pcbnew.FromMM(0.2)); dflt.SetViaDiameter(pcbnew.FromMM(0.6)); dflt.SetViaDrill(pcbnew.FromMM(0.3))
def mkclass(name,w,cl,prio,nets,dp=None):
    nc=pcbnew.NETCLASS(name); nc.SetTrackWidth(pcbnew.FromMM(w)); nc.SetClearance(pcbnew.FromMM(cl)); nc.SetViaDiameter(pcbnew.FromMM(0.6)); nc.SetViaDrill(pcbnew.FromMM(0.3)); nc.SetPriority(prio)
    if dp: nc.SetDiffPairWidth(pcbnew.FromMM(dp[0])); nc.SetDiffPairGap(pcbnew.FromMM(dp[1]))
    ns.SetNetclass(name,nc)
    for n in nets: ns.SetNetclassPatternAssignment(n,name)
mkclass('Bus5V',0.8,0.15,0,['/5V_BUS'])
mkclass('Power',0.3,0.15,1,['+5V','+3V3','GND','VBUS','Net-(Q1-D)'])
mkclass('USB',0.25,0.15,2,['/USB_DP','/USB_DM'],dp=(0.25,0.15))
board.SetFileName(PRJ+'cc24.kicad_pcb')
tb=board.GetTitleBlock(); tb.SetTitle('CC24 replica - 3-clock board'); tb.SetRevision('0.1'); board.SetTitleBlock(tb)
pcbnew.SaveBoard(PRJ+'cc24.kicad_pcb',board)
# report bboxes
out={}
for fp in board.GetFootprints():
    bb=fp.GetBoundingBox(False)
    out[fp.GetReference()]=[round(pcbnew.ToMM(bb.GetLeft())-OX,2),round(pcbnew.ToMM(bb.GetTop())-OY,2),round(pcbnew.ToMM(bb.GetRight())-OX,2),round(pcbnew.ToMM(bb.GetBottom())-OY,2),'B' if fp.IsFlipped() else 'F']
json.dump(out,open(sys.argv[2],'w'),indent=0)
print('saved',len(comps),'parts')
