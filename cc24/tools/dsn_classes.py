# Add Power / Bus5V net classes to a pcbnew-exported Specctra DSN (pcbnew's python export ignores project netclasses)
import sys,re
f=sys.argv[1]; t=open(f,encoding='utf-8').read()
power=['+3V3','+5V','GND','VBUS','"Net-(Q1-D)"']; bus=['/5V_BUS']
a=t.index('(class kicad_default'); i=a; depth=0
while True:
    if t[i]=='(': depth+=1
    elif t[i]==')':
        depth-=1
        if depth==0: break
    i+=1
blk=t[a:i+1]
head,rest=blk.split('(circuit',1)
toks=head.split()
toks=[x for x in toks if x not in power+bus]
via=re.search(r'\(use_via ([^)]+)\)',rest).group(1)
newblk=' '.join(toks)+'\n      (circuit'+rest
extra=f'''
    (class Power {' '.join(power)}
      (circuit (use_via {via}))
      (rule (width 300) (clearance 200))
    )
    (class Bus5V {' '.join(bus)}
      (circuit (use_via {via}))
      (rule (width 600) (clearance 250))
    )'''
t=t[:a]+newblk+extra+t[i+1:]
open(f,'w',encoding='utf-8').write(t); print('ok')
KEEP_GND=True
# drop GND from autorouting: it is connected by the F/B pours, via-in-pad and stitching vias
t=open(f,encoding='utf-8').read()
if KEEP_GND: a=None
else: a=t.index('(net GND'); i=a; d=0
while a is not None:
    if t[i]=='(': d+=1
    elif t[i]==')':
        d-=1
        if d==0: break
    i+=1
if a is not None:
    t=t[:a]+t[i+1:]
    t=t.replace('(class Power +3V3 +5V GND VBUS','(class Power +3V3 +5V VBUS')
    open(f,'w',encoding='utf-8').write(t); print('GND removed')
# JLCPCB allows 0.127 mm; route with 0.15 mm clearance for signals and power to free up the QFN escapes
t=open(f,encoding='utf-8').read()
t=t.replace('(clearance 200)','(clearance 150)').replace('(rule (width 300) (clearance 150))','(rule (width 300) (clearance 150))')
open(f,'w',encoding='utf-8').write(t); print('clearance 150')
