# Add test points TP1..TP7 to bus.kicad_sch (copies Connector:TestPoint into lib_symbols, places instances + labels)
import uuid, json, subprocess, sys
SCH='bus.kicad_sch'; LIB='C:/Program Files/KiCad/10.0/share/kicad/symbols/Connector.kicad_sym'
PATH='/e758663f-11d2-45f7-b051-f67e77fe6298/2ac5915a-8651-4b28-9608-d8943ab0f896'
TPS=[('TP1','5V_BUS'),('TP2','+3V3'),('TP3','GND'),('TP4','SDA'),('TP5','SCL'),('TP6','SYNC_IN'),('TP7','SYNC_OUT')]
FP='TestPoint:TestPoint_Pad_D1.5mm'
t=open(SCH,encoding='utf-8').read()
if '"TP1"' in t: sys.exit('already added')
lib=open(LIB,encoding='utf-8').read()
i=lib.index('(symbol "TestPoint"\n'); d=0; j=i
while True:
    if lib[j]=='(': d+=1
    elif lib[j]==')':
        d-=1
        if d==0: break
    j+=1
sym=lib[i:j+1].replace('(symbol "TestPoint"\n','(symbol "Connector:TestPoint"\n',1)
sym='\n'.join('\t'+l for l in sym.split('\n'))
k=t.index('(lib_symbols')+len('(lib_symbols')
t=t[:k]+'\n'+sym+t[k:]
def prop(name,val,x,y,hide=False):
    return f'\t\t(property "{name}" "{val}"\n\t\t\t(at {x} {y} 0)\n'+('\t\t\t(hide yes)\n' if hide else '')+'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n'
out=[]; labels=[]
for n,(ref,net) in enumerate(TPS):
    x=round(30.48+12.7*n,2); y=185.42
    out.append('\t(symbol\n\t\t(lib_id "Connector:TestPoint")\n'+f'\t\t(at {x} {y} 0)\n\t\t(unit 1)\n\t\t(in_bom no)\n\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid "{uuid.uuid4()}")\n'
      +prop('Reference',ref,x,y-6.86)+prop('Value',net,x,y-5.08)+prop('Footprint',FP,x,y,True)+prop('Datasheet','',x,y,True)+prop('Description','test point',x,y,True)
      +f'\t\t(pin "1"\n\t\t\t(uuid "{uuid.uuid4()}")\n\t\t)\n\t\t(instances\n\t\t\t(project "cc24"\n\t\t\t\t(path "{PATH}"\n\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)')
    labels.append({"x":x,"y":y,"o":270,"net":net,"kind":"label"})
t=t.rstrip()[:-1].rstrip()+'\n'+'\n'.join(out)+'\n)\n'
open(SCH,'w',encoding='utf-8',newline='\n').write(t)
json.dump(labels,open('route/tp_labels.json','w'))
print('ok')
