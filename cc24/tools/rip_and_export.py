# Import an SES onto the GND-prepped placed board, rip up the nets given on the command line
# (nets Freerouting 2.1 left incomplete), and export a DSN so the router only redoes those.
import pcbnew, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
b=pcbnew.LoadBoard(os.path.abspath('route/cc24_placed_gndprep.kicad_pcb'))
for ses in sys.argv[1].split(','):
    assert pcbnew.ImportSpecctraSES(b, os.path.abspath(ses))
rip=set(sys.argv[2:]); n=0
for t in list(b.GetTracks()):
    if t.GetNetname() in rip and not t.IsLocked(): b.Remove(t); n+=1
b.BuildConnectivity()
pcbnew.SaveBoard(os.path.abspath('route/stage.kicad_pcb'),b)
print('ripped',n, pcbnew.ExportSpecctraDSN(b,'route/stage.dsn'))
