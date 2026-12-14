#!/bin/sh
# usage: tools/route_variant.sh <name> <layers> <minutes>
# placed board -> GND prep -> DSN -> Freerouting 2.6 (headless, Java 25) -> SES import -> pours/stitching -> DRC
set -e
V=$1; LAYERS=$2; MIN=${3:-10}
cd "$(dirname "$0")/.."
PY="/c/Program Files/KiCad/10.0/bin/python.exe"
J="/c/Program Files/Eclipse Adoptium/jre-25.0.5.10002-hotspot/bin/java.exe"
NET="${NETLIST:-route/cc24.net}"
"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" sch export netlist --format kicadsexpr -o "$NET" cc24.kicad_sch >/dev/null
"$PY" tools/build_pcb.py "$NET" route/bbox_$V.json $LAYERS 2>&1 | grep -v "memory leak" | tail -1
"$PY" tools/gnd_prep.py 2>&1 | grep -v "memory leak" | tail -1
[ -n "$BUS" ] && "$PY" tools/bus_route.py 2>&1 | grep -v "memory leak" | tail -1
cp cc24.kicad_pcb route/${V}_prep.kicad_pcb
"$PY" -c "import pcbnew; b=pcbnew.LoadBoard('cc24.kicad_pcb'); print('dsn', pcbnew.ExportSpecctraDSN(b,'route/$V.dsn'))"
"$PY" - route/$V.dsn <<'PYEOF'
import re,sys
f=sys.argv[1]; t=open(f,encoding='utf-8').read()
out=[]
for blk in re.split(r'(?=\n    \(class )',t):
    if '(class Bus5V' not in blk: blk=blk.replace('(clearance 200)','(clearance 150)')
    out.append(blk)
open(f,'w',encoding='utf-8').write(''.join(out))
PYEOF
rm -f route/$V.ses
FREEROUTING__ROUTER__JOB_TIMEOUT="00:$(printf %02d $MIN):00" "$J" -jar ../cc24_tools/freerouting-2.6.0.jar -de route/$V.dsn -do route/$V.ses --gui.enabled=false --router.job_timeout="00:$(printf %02d $MIN):00" --router.automatic_neckdown=false > route/fr_$V.log 2>&1 || true
grep -E "incomplete connections" route/fr_$V.log | tail -1 | cut -c40-250
cp route/${V}_prep.kicad_pcb cc24.kicad_pcb
cp route/$V.ses route/cc24.ses
"$PY" tools/post_route.py ses 2>&1 | grep -v -E "assert|memory leak" | tail -1
REFILL=1 sh tools/drc.sh 3 | grep -v -E "silk_edge|Edge.Cuts"
cp cc24.kicad_pcb cc24_$V.kicad_pcb
echo "variant $V done"
