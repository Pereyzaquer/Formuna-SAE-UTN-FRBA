#!/usr/bin/env python3
"""KiCad 8: agrega alimentaciones y protecciones APPS/BSE a ECU_FSAE_inventario.
Ejecutar con KiCad cerrado. No modifica el PCB. Genera backup y hojas nuevas.
Diseno preliminar: no fabricar ni habilitar traccion sin validar el informe.
"""
from pathlib import Path
import argparse, re, uuid, shutil, datetime, json, math, csv
LIB='ECU_SensorSafety'
ROOT='ECU_FSAE.kicad_sch'
POWER='power_supplies.kicad_sch'
PROTECT='sensor_protection.kicad_sch'

def uid(): return str(uuid.uuid4())
def q(x): return json.dumps(str(x),ensure_ascii=False)
def n(x): return ('%.5f'%x).rstrip('0').rstrip('.') or '0'
def xy(x,y): return f'{n(x)} {n(y)}'
def prop(k,v,x=0,y=0,hidden=False):
 return f'(property {q(k)} {q(v)} (at {xy(x,y)} 0) (effects (font (size 1.0 1.0))'+(' (hide yes)' if hidden else '')+'))'
def end_expr(s,i):
 depth=0; quote=False; esc=False
 for j in range(i,len(s)):
  c=s[j]
  if quote:
   if esc: esc=False
   elif c=='\\': esc=True
   elif c=='"': quote=False
  elif c=='"': quote=True
  elif c=='(': depth+=1
  elif c==')':
   depth-=1
   if not depth:return j+1
 raise ValueError('S-expression incompleta')
def balanced(s):
 t=s.lstrip(); assert t.startswith('(') and not t[end_expr(t,0):].strip()
def outer(s,tag):
 # Direct children only, independent of indentation.
 i=s.index('(')+1
 while i<len(s):
  if s[i]=='(':
   j=end_expr(s,i); b=s[i:j]
   if re.match(r'\('+re.escape(tag)+r'(?:\s|\))',b):yield b
   i=j
  elif s[i]=='"':
   i+=1
   while i<len(s):
    if s[i]=='\\':i+=2;continue
    if s[i]=='"':i+=1;break
    i+=1
  else:i+=1

def add(s,*blocks):return s[:s.rfind(')')]+'\n'+'\n'.join('\t'+b for b in blocks)+'\n)\n'
def line(points):return '(polyline (pts '+' '.join(f'(xy {xy(*p)})' for p in points)+') (stroke (width 0.254) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2):return f'(rectangle (start {xy(x1,y1)}) (end {xy(x2,y2)}) (stroke (width 0.254) (type default)) (fill (type background)))'
# pin: num, name, electrical type, x, y (library coordinates), angle, length
H=[('1','1','passive',-5.08,0,0,2.54),('2','2','passive',5.08,0,180,2.54)]
V=[('1','1','passive',0,5.08,270,2.54),('2','2','passive',0,-5.08,90,2.54)]
D=[('1','K','passive',0,5.08,270,2.54),('2','A','passive',0,-5.08,90,2.54)]
DH=[('1','K','passive',5.08,0,180,2.54),('2','A','passive',-5.08,0,0,2.54)]
LDO=[('1','IN','power_in',-12.7,0,0,2.54),('3','OUT','power_out',12.7,0,180,2.54),('2','GND/TAB','power_in',0,-10.16,90,2.54)]
CMP=[('3','1IN+','input',-12.7,5.08,0,2.54),('2','1IN-','input',-12.7,0,0,2.54),('5','2IN+','input',-12.7,-5.08,0,2.54),('6','2IN-','input',-12.7,-10.16,0,2.54),('1','1OUT','open_collector',12.7,5.08,180,2.54),('7','2OUT','open_collector',12.7,-5.08,180,2.54),('8','V+','power_in',0,12.7,270,2.54),('4','V-','power_in',0,-15.24,90,2.54)]
CON=[('1','LV+','passive',7.62,2.54,180,2.54),('2','GND','passive',7.62,-2.54,180,2.54)]
SPECS={
 'R_H':('R',H,rect(-2.54,1.0,2.54,-1.0),True),
 'R_V':('R',V,rect(-1.0,2.54,1.0,-2.54),True),
 'Fuse':('F',H,rect(-2.54,1.27,2.54,-1.27)+line([(-2.54,0),(2.54,0)]),True),
 'C':('C',V,line([(0,2.54),(0,0.76)])+line([(-2.54,0.76),(2.54,0.76)])+line([(-2.54,-0.76),(2.54,-0.76)])+line([(0,-0.76),(0,-2.54)]),True),
 'TVS':('D',D,line([(-2.0,1.3),(2.0,1.3),(2.0,2.0)])+line([(-2.0,1.3),(-2.0,0.6)])+line([(-1.7,-1.7),(1.7,-1.7),(0,1.3),(-1.7,-1.7)])+line([(0,2.54),(0,1.3)])+line([(0,-1.7),(0,-2.54)]),True),
 'Schottky_V':('D',D,line([(-2,0.9),(2,0.9),(2,1.5),(1.5,1.5)])+line([(-2,0.9),(-2,0.3),(-1.5,0.3)])+line([(-1.7,-1.7),(1.7,-1.7),(0,0.9),(-1.7,-1.7)])+line([(0,2.54),(0,0.9)])+line([(0,-1.7),(0,-2.54)]),True),
 'Schottky_H':('D',DH,line([(0.9,-2),(0.9,2),(1.5,2),(1.5,1.5)])+line([(0.9,-2),(0.3,-2),(0.3,-1.5)])+line([(-1.7,-1.7),(-1.7,1.7),(0.9,0),(-1.7,-1.7)])+line([(2.54,0),(0.9,0)])+line([(-1.7,0),(-2.54,0)]),True),
 'TPS7B69_DCY':('U',LDO,rect(-10.16,5.08,10.16,-7.62),False),
 'TLV1702_DGK':('U',CMP,rect(-10.16,10.16,10.16,-12.7),False),
 'LV_Input':('J',CON,rect(-3.81,5.08,5.08,-5.08),False),
}
def symbol(name,embedded=False):
 ref,pins,graphic,hide=SPECS[name]; full=LIB+':'+name if embedded else name
 pintext=''.join(f'(pin {t} line (at {xy(x,y)} {a}) (length {n(l)}) (name {q(pn)} (effects (font (size 0.9 0.9)))) (number {q(no)} (effects (font (size 0.9 0.9)))))' for no,pn,t,x,y,a,l in pins)
 return f'(symbol {q(full)} (pin_names (offset 0.5)'+(' hide' if hide else '')+') (exclude_from_sim no) (in_bom yes) (on_board yes) '+prop('Reference',ref,0,7.62)+prop('Value',name,0,-7.62)+prop('Footprint','',hidden=True)+prop('Datasheet','',hidden=True)+f'(symbol {q(name+"_0_1")} {graphic})(symbol {q(name+"_1_1")} {pintext}))'
def label(net,x,y,a=0,global_=True):
 just={0:'left',180:'right',90:'left',270:'left'}[a]
 if global_:return f'(global_label {q(net)} (shape passive) (at {xy(x,y)} {a}) (effects (font (size 0.9 0.9)) (justify {just})) (uuid {q(uid())}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {xy(x,y)} 0) (effects (font (size 1 1)) (hide yes))))'
 return f'(label {q(net)} (at {xy(x,y)} {a}) (effects (font (size 0.9 0.9)) (justify {just} bottom)) (uuid {q(uid())}))'
def wire(x,y,x2,y2):return f'(wire (pts (xy {xy(x,y)}) (xy {xy(x2,y2)})) (stroke (width 0) (type default)) (uuid {q(uid())}))'
def note(t,x,y,size=1.2):return f'(text {q(t)} (at {xy(x,y)} 0) (effects (font (size {size} {size})) (justify left)) (uuid {q(uid())}))'
class Sheet:
 def __init__(self,name,rootid,sheetid):self.name=name;self.path='/'+rootid+'/'+sheetid;self.parts=[];self.items=[];self.libs=set();self.refs=set()
 def part(self,kind,ref,val,fp,x,y,nets,mpn='',lcsc='',source='',comment='',dnp=False):
  assert ref not in self.refs;self.refs.add(ref);self.libs.add(kind)
  pins=SPECS[kind][1];assert set(nets)=={p[0] for p in pins},(ref,nets)
  # field placement: vertical devices to right, horizontal above, IC above/below.
  if kind in ('C','R_V','TVS','Schottky_V'):px=x+5.08; ry=y-1.27; vy=y+1.27
  elif kind=='TLV1702_DGK':px=x+12.7;ry=y-13.97;vy=y-11.43
  else:px=x;ry=y-8.89 if kind=='TPS7B69_DCY' else y-3.81;vy=ry-2.54
  b=f'(symbol (lib_id {q(LIB+":"+kind)}) (at {xy(x,y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {q(uid())}) '+prop('Reference',ref,px,ry)+prop('Value',val,px,vy)+prop('Footprint',fp,x,y,True)+prop('Datasheet','',x,y,True)
  for k,v in [('MPN',mpn),('LCSC',lcsc),('Montaje',source),('Revision',comment)]:
   if v:b+=prop(k,v,x,y,True)
  for p in pins:b+=f'(pin {q(p[0])} (uuid {q(uid())}))'
  b+=f'(instances (project "ECU_FSAE" (path {q(self.path)} (reference {q(ref)}) (unit 1)))))';self.items.append(b)
  for no,pn,t,dx,dy,a,l in pins:
   ax,ay=x+dx,y-dy;net=nets[no]
   if net is None:self.items.append(f'(no_connect (at {xy(ax,ay)}) (uuid {q(uid())}))');continue
   # Extend outward 2.54 mm; vertical labels are horizontal on short vertical stubs.
   # Avoid inter-pin wires on dense comparator; labels use 0/180 on horizontal pins.
   ox,oy={0:(-2.54,0),180:(2.54,0),90:(0,2.54),270:(0,-2.54)}[a]
   bx,by=ax+ox,ay+oy
   self.items.append(wire(ax,ay,bx,by));self.items.append(label(net,bx,by,0 if a!=0 else 180))
  self.parts.append([ref,val,fp,mpn,lcsc,source,comment,('DNP' if dnp else 'FIT')])
 def render(self):
  s=f'(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0") (uuid {q(uid())}) (paper "A3")\n(lib_symbols\n'+'\n'.join(symbol(k,True) for k in sorted(self.libs))+')\n'+'\n'.join(self.items)+'\n)\n';balanced(s);return s
 def text(self,t,x,y,size=1.2):self.items.append(note(t,x,y,size))

RFP='Resistor_SMD:R_0603_1608Metric';C0603='Capacitor_SMD:C_0603_1608Metric';C1206='Capacitor_SMD:C_1206_3216Metric';C0805='Capacitor_SMD:C_0805_2012Metric'
FUSE='Fuse:Fuse_2410_6125Metric';SMA='Diode_SMD:D_SMA';SOD323='Diode_SMD:D_SOD-323';SOD523='Diode_SMD:D_SOD-523';SOD123='Diode_SMD:D_SOD-123F';LDOfp='Package_TO_SOT_SMD:SOT-223-3_TabPin2';CMPfp='Package_SO:VSSOP-8_3x3mm_P0.65mm'
# Row geometry, in mm. The two regulator grounds (2 and physical tab 4) are both pad 2 in standard footprint.
CHANNELS=[('PPS1','PPS1_Output','APPS1'),('PPS2','PPS2_Output','APPS2'),('BSE','BSE_Data','BSE')]
def power_sheet(rootid,sid):
 s=Sheet(POWER,rootid,sid);s.text('ALIMENTACIONES INDEPENDIENTES APPS1 / APPS2 / BSE — PRELIMINAR',18,12,1.8)
 s.text('LV_BAT+ = entrada LV protegida por rama. No unir las tres salidas de 5 V. GND comun.',18,20)
 s.text('J501: entrada LV dedicada (confirmar huella y polaridad con el arnes).',18,27)
 # Existing 4-pin Mini50 library; reserve two contacts, use distinctive housing/key if available.
 # Deliberately use two-pin Micro-Fit exact MPN, footprint from user library if present, otherwise pending explicit.
 s.part('LV_Input','J501','LV IN / Micro-Fit 2','',48,43,{'1':'LV_BAT+','2':'GND'},'0440670201','','Inventario','Importar footprint exacto 44067-0201; no usar Mini50 de sensores')
 for i,(ch,_,desc) in enumerate(CHANNELS):
  b=510+i*20;y=75+i*66; fused=ch+'_LV_FUSED';lv=ch+'_LV_PROT';v5=ch+'_5V_PRE';out=ch+'_5V';a3=ch+'_A3V3'
  s.text(desc+' — ramas 5 V sensor y 3,3 V AFE',18,y-16,1.5)
  s.part('Fuse',f'F{b}', '250mA* LV',FUSE,48,y,{'1':'LV_BAT+','2':fused},'0451.250MRL','','Compra','Provisional: curva e I2t a validar')
  s.part('Schottky_H',f'D{b}','SS34',SMA,100,y,{'1':lv,'2':fused},'SS34','C8678','Compra','Proteccion inversa; validar pulso y caida')
  s.part('TVS',f'D{b+1}','SMF18A',SOD123,142,y+22,{'1':lv,'2':'GND'},'SMF18A','','Compra','18V VRWM; validar energia y huella')
  s.part('C',f'C{b}','10uF 50V',C1206,181,y+22,{'1':lv,'2':'GND'},'CL31A106KBHNNNE','C13585','JLC Basic','Verificar capacidad efectiva')
  s.part('TPS7B69_DCY',f'U{b}','TPS7B6950-Q1',LDOfp,211,y,{'1':lv,'2':'GND','3':v5},'TPS7B6950QDCYRQ1','','Compra','150mA max; verificar disipacion; tab GND')
  s.part('C',f'C{b+1}','10uF 25V',C0805,266,y+22,{'1':v5,'2':'GND'},'CL21A106KAYNNNE','C15850','JLC Basic','Cout efectivo >=2.2uF')
  s.part('Fuse',f'F{b+1}','125mA* sensor',FUSE,306,y,{'1':v5,'2':out},'0451.125MRL','','Compra','Provisional: corriente sensor y selectividad')
  s.part('TVS',f'D{b+2}','SMF6.0A*',SOD123,365,y+22,{'1':out,'2':'GND'},'SMF6.0A','','Compra','TVS transitorio; no garantiza max sensor ni LDO')
  # 3.3 V branch independently generated from protected LV, not downstream of sensor fuse.
  s.part('TPS7B69_DCY',f'U{b+1}','TPS7B6933-Q1',LDOfp,211,y+42,{'1':lv,'2':'GND','3':a3},'TPS7B6933QDCYRQ1','','Compra','Tab GND; alimenta AFE existente')
  s.part('C',f'C{b+2}','10uF 25V',C0805,266,y+42,{'1':a3,'2':'GND'},'CL21A106KAYNNNE','C15850','JLC Basic','Cout efectivo >=2.2uF')
  s.part('TVS',f'D{b+3}','PESD3V3S1UB',SOD523,342,y+42,{'1':a3,'2':'GND'},'PESD3V3S1UB,115','','Compra','ESD solamente; no OVP sostenida')
 s.text('* Fusibles, TVS y disipacion a dimensionar con corriente real y ensayos de falla. No fabricar sin revision.',18,276)
 return s

def protect_sheet(rootid,sid):
 s=Sheet(PROTECT,rootid,sid);s.text('PROTECCION ADC Y COMPARADORES DE VENTANA — PRELIMINAR',18,12,1.8)
 s.text('Clamps Schottky posteriores a R403/R406/R409. Umbrales de ejemplo; ajustar con curvas de sensores.',18,20)
 for i,(ch,signal,desc) in enumerate(CHANNELS):
  b=610+i*20;y=58+i*74;lo=ch+'_VLO';hi=ch+'_VHI';fault=ch+'_FAULT_N'
  s.text(desc+' — salida activa baja / EXTI flanco descendente',18,y-23,1.5)
  # Two clamps on ADC-side net, not on high impedance divider; common MCU rail used as clamp reference.
  s.part('Schottky_V',f'D{b}','BAT54WS',SOD323,40,y-2.54,{'1':'MCU_3V3','2':signal},'BAT54WS-7-F','','Inventario','Clamp positivo; comprobar Vf/I y absorcion de rail')
  s.part('Schottky_V',f'D{b+1}','BAT54WS',SOD323,40,y+22.86,{'1':signal,'2':'GND'},'BAT54WS-7-F','','Inventario','Clamp negativo; comprobar limites ADC')
  s.part('R_V',f'R{b}','1M',RFP,94,y+22.86,{'1':signal,'2':'GND'},'','','Compra','Pull-down, efecto sobre ganancia <0.2% nominal')
  # Threshold dividers powered by MCU rail; 0.30 V low, 2.48 V high (sensor approx 0.54–4.50 V).
  s.part('R_V',f'R{b+1}','100k 1%',RFP,145,y-2.54,{'1':'MCU_3V3','2':lo},'','C25803','JLC Basic','Umbral bajo provisional')
  s.part('R_V',f'R{b+2}','10k 1%',RFP,145,y+22.86,{'1':lo,'2':'GND'},'0603WAF1002T5E','C25804','JLC Basic','Umbral bajo provisional')
  s.part('R_V',f'R{b+3}','33k 1%',RFP,197,y-2.54,{'1':'MCU_3V3','2':hi},'','','Compra','Umbral alto provisional')
  s.part('R_V',f'R{b+4}','100k 1%',RFP,197,y+22.86,{'1':hi,'2':'GND'},'','C25803','JLC Basic','Umbral alto provisional')
  s.part('TLV1702_DGK',f'U{b}','TLV1702-Q1',CMPfp,277,y+5.08,{'3':signal,'2':lo,'5':hi,'6':signal,'1':fault,'7':fault,'8':'MCU_3V3','4':'GND'},'TLV1702AQDGKRQ1','','Inventario','Open collector wired-AND: bajo fuera de ventana')
  s.part('R_V',f'R{b+5}','10k',RFP,365,y-2.54,{'1':'MCU_3V3','2':fault},'0603WAF1002T5E','C25804','JLC Basic','Pull-up 3.3V')
  s.part('C',f'C{b}','100nF 50V',C0603,365,y+22.86,{'1':'MCU_3V3','2':'GND'},'CC0603KRX7R9BB104','C14663','JLC Basic','Desacoplamiento comparador')
 s.text('Comparadores activos con MCU encendida. Verificar secuencia de encendido, fallas de alimentacion y saturacion AFE.',18,278)
 return s

def sheetblock(name,file,x,y,rootid,sid,page):
 w=60.96;h=20.32
 return f'(sheet (at {xy(x,y)}) (size {xy(w,h)}) (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {q(sid)}) (property "Sheetname" {q(name)} (at {xy(x,y-0.7)} 0) (effects (font (size 1.27 1.27)) (justify left bottom))) (property "Sheetfile" {q(file)} (at {xy(x,y+h+0.7)} 0) (effects (font (size 1.27 1.27)) (justify left top))) (instances (project "ECU_FSAE" (path {q("/"+rootid)} (page {q(page)})))))'

def get_at(b):
 m=re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)',b)
 return tuple(map(float,m.groups())) if m else None

def root_pins(root):
 libs=next(outer(root,'lib_symbols')); nuc=next((b for b in outer(libs,'symbol') if 'NUCLEO-H753ZI' in b.split('"')[1]),None)
 if not nuc:raise ValueError('No se encontro simbolo NUCLEO')
 units={}
 for b in outer(nuc,'symbol'):
  m=re.search(r'_(\d+)_[01]"',b)
  if not m:continue
  u=int(m[1]);units.setdefault(u,[])
  for p in outer(b,'pin'):
   a=get_at(p);name=re.search(r'\(name\s+"([^"]+)"',p);num=re.search(r'\(number\s+"([^"]+)"',p)
   if a and name and num:units[u].append((name[1],num[1],a))
 result={}
 for b in outer(root,'symbol'):
  if not re.search(r'\(lib_id\s+"[^"]*NUCLEO-H753ZI',b):continue
  u=int(re.search(r'\(unit\s+(\d+)',b)[1]);x,y,a=get_at(b)
  if re.search(r'\(mirror\s',b):raise ValueError('NUCLEO espejada: revisar manualmente')
  t=math.radians(a);co=math.cos(t);si=math.sin(t)
  for name,num,(px,py,pa) in units.get(u,[]):
   ax=x+px*co-py*si;ay=y-px*si-py*co
   # world pin direction, outward from symbol, derived from original angle.
   aa=(pa+a)%360;out={0:(-1,0),90:(0,1),180:(1,0),270:(0,-1)}[round(aa)%360]
   result[num]=(name,round(ax,5),round(ay,5),out)
 return result

def near(a,b):return abs(a[0]-b[0])<.02 and abs(a[1]-b[1])<.02

def occupied(root,pt):
 for tag in ('wire','label','global_label','hierarchical_label','no_connect','junction'):
  for b in outer(root,tag):
   if tag=='wire':
    p=[tuple(map(float,m)) for m in re.findall(r'\(xy\s+([-\d.]+)\s+([-\d.]+)\)',b)]
    if len(p)==2:
     a,c=p
     if (abs(a[0]-c[0])<.02 and abs(pt[0]-a[0])<.02 and min(a[1],c[1])-.02<=pt[1]<=max(a[1],c[1])+.02) or (abs(a[1]-c[1])<.02 and abs(pt[1]-a[1])<.02 and min(a[0],c[0])-.02<=pt[0]<=max(a[0],c[0])+.02):return True
   else:
    m=re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)',b)
    if m and near(pt,tuple(map(float,m.groups()))):return True
 return False

ROOT_MAP=[('CN12_59','PF12','PPS1_FAULT_N'),('CN12_57','PF13','PPS2_FAULT_N'),('CN12_50','PF14','BSE_FAULT_N'),('CN11_16','3V3','MCU_3V3'),('CN11_19','GND_CN11','GND')]
def patch_root(root,ids):
 rootid=re.search(r'\(uuid\s+"([^"]+)"',root)[1];pins=root_pins(root);extras=[];log=[]
 for num,name,net in ROOT_MAP:
  if num not in pins or pins[num][0]!=name:raise ValueError('Pinout inesperado: '+num+' '+name)
  _,x,y,(dx,dy)=pins[num]
  if occupied(root,(x,y)):raise ValueError(f'{num} {name} ya conectado; no se sobreescribe. Revisar {net}.')
  # For the 3 adjacent GPIOs, vertical labels follow the existing project's style.
  bx=x+2.54*dx;by=y+2.54*dy
  if occupied(root,(bx,by)):raise ValueError(f'No hay espacio libre para {net} en {num}')
  angle={(0,-1):90,(0,1):270,(-1,0):180,(1,0):0}[(dx,dy)]
  extras.extend([wire(x,y,bx,by),label(net,bx,by,angle)]);log.append(f'{net}: {name} / {num}')
 if not re.search(r'\(paper\s+"A4"\)',root):raise ValueError('Se esperaba raiz A4; revisar posicion de hojas')
 root=re.sub(r'\(paper\s+"A4"\)','(paper "A3")',root,count=1)
 extras.extend([sheetblock('Power supplies',POWER,17.78,200.66,rootid,ids[0],'6'),sheetblock('Sensor protection',PROTECT,93.98,200.66,rootid,ids[1],'7')])
 out=add(root,*extras);balanced(out);return out,rootid,log

def symtable(s):
 if not s:s='(sym_lib_table (version 7))\n'
 if not re.match(r'\s*\(sym_lib_table\b',s):raise ValueError('sym-lib-table invalida; corregir primero')
 if re.search(r'\(name\s+"?'+LIB+r'"?\s*\)',s):raise ValueError('Libreria ya registrada')
 return add(s,f'(lib (name {q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "Sensor safety - preliminar"))')

REPORT='''REVISION PRELIMINAR - NO FABRICAR / NO HABILITAR TRACCION
- Se conservan J1/J2 y el acondicionamiento original (220k/270k, TLV9001, 1k/10nF). 5 V => 2.755 V nominal antes de tolerancias.
- Tres ramas LV con fusibles, diodo contra inversion, SMF18A, regulador 5 V y fusible/TVS en salida; 3.3 V AFE separado de la salida del sensor. GND comun, no aislamiento galvanico.
- J501 Micro-Fit del inventario: asignar footprint exacto (no se inventa una huella). Si ya hay entrada LV general, conectar LV_BAT+ a esa entrada y eliminar J501 tras revision. Conectores no estancos: resolver gabinete IP67.
- Los TPS7B69 DCY son nuevos, no constan en inventario. Limite 150 mA no es capacidad garantizada termicamente; P=(Vin-Vout)*I. Para 16.8 V y 100 mA: 1.18 W en LDO 5 V. Verificar corriente, temperatura, cobre, derating y transitorios; cambiar a buck si hace falta. Capacitores: comprobar C efectiva bajo polarizacion.
- Fusibles 250mA/125mA son candidatos, no seleccion final. El limite de corriente del LDO puede impedir apertura del fusible: verificar curvas, selectividad, fallas sostenidas, proteccion del cable y capacidad de corte. SMF18A: VRWM18 V, seleccionado provisionalmente para LV de hasta 16.8 V; comprobar tension de clamp, energia y regulador. SMF6.0A no protege contra toda sobretension ni OVP DC; seleccionar con maximo absoluto del sensor y del LDO. PESD3V3S1UB es ESD, no OVP DC; verificar corriente de fuga a 3.3 V + tolerancia, o sustituir por dispositivo con VRWM adecuado.
- Clamps BAT54WS son propuesta temporal, no el integrado solicitado al otro miembro. Verificar Vf con corriente/temperatura, fuga, maximos ADC y capacidad de absorcion del rail MCU_3V3; no conectar a un rail sin capacidad de absorcion ni asumir proteccion con MCU apagada. Requiere ensayo ESD, pico negativo/positivo, inyeccion y backpower. Sustituir por circuito del equipo cuando se reciba.
- TLV1702AQDGKRQ1: dos salidas open collector unidas, pull-up a 3.3 V MCU. Bajo fuera de ventana. Ventana nominal ejemplo: 0.300..2.481 V ADC (~0.544..4.50 V sensor). No es especificacion del sensor; si 0..5 V es valido se producirian falsos fallos. Definir umbrales/calibracion, tolerancias, histeresis y respuesta antes de habilitar. Verificar perdida de rail AFE, circuito abierto, cortos, saturacion y secuencia de encendido; comparador no sustituye diagnostico de plausibilidad ni BSPD.
- GPIO PF12/13/14 propuestos con EXTI12/13/14 (vector compartido EXTI15_10); confirmar mapeo NUCLEO/pinout y conflictos con otros perifericos. Firmware debe leer nivel al arrancar, diagnosticar fallas y enclavar estado seguro.
- Se esperan avisos ERC de power_in sin power_out en nodos tras fusible/diodo y en GND/MCU_3V3; agregar PWR_FLAG solo tras verificar la fuente real. No se modifica PCB, ni shutdown circuit, BSPD o alimentacion general de NUCLEO. Ejecutar ERC, revisar esquematico visualmente, netlist, footprint/pad, y F8. No se ejecuto KiCad ERC en el entorno generador.
Fuentes: https://www.ti.com/lit/ds/symlink/tps7b69-q1.pdf ; https://www.ti.com/product/TLV1702-Q1 ; https://www.st.com/resource/en/datasheet/stm32h753ai.pdf ; https://jlcpcb.com/parts/basic_parts
'''

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',nargs='?',default='.',type=Path);p.add_argument('--dry-run',action='store_true');a=p.parse_args();d=a.project.resolve()
 rootfile=d/ROOT;tele=d/'telemetria.kicad_sch';table=d/'sym-lib-table';libfile=d/(LIB+'.kicad_sym')
 root=rootfile.read_text(encoding='utf-8-sig');ts=tele.read_text(encoding='utf-8-sig');balanced(root);balanced(ts)
 if any((d/f).exists() for f in (POWER,PROTECT,libfile.name)):raise ValueError('Ya hay hojas/libreria nuevas. No se sobreescriben.')
 # Verify exact expected global labels and AFE series resistors; do not overwrite if design differs.
 labels=[re.search(r'\(global_label\s+"([^"]+)"',b)[1] for b in outer(ts,'global_label')]
 for ch,sig,_ in CHANNELS:
  for net in (ch+'_5V',ch+'_A3V3',sig):
   if net not in labels:raise ValueError('Falta net '+net+' en telemetria')
 for ref in ('R403','R406','R409','U401','U402','U403'):
  if not any(re.search(r'\(property\s+"Reference"\s+"'+ref+r'"',b) for b in outer(ts,'symbol')):raise ValueError('Falta '+ref)
 ids=[uid(),uid()];newroot,rid,log=patch_root(root,ids)
 power=power_sheet(rid,ids[0]);prot=protect_sheet(rid,ids[1]);allparts=power.parts+prot.parts
 oldrefs=set(re.findall(r'\(property\s+"Reference"\s+"([A-Z]+\d+)"', '\n'.join(f.read_text(encoding='utf-8-sig') for f in d.glob('*.kicad_sch'))))
 if oldrefs & (power.refs|prot.refs):raise ValueError('Referencias duplicadas: '+str(oldrefs & (power.refs|prot.refs)))
 lib='(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+'\n'.join(symbol(k) for k in sorted(power.libs|prot.libs))+')\n';balanced(lib)
 # If exact footprint has already been imported in ECU_Inventario, use it; otherwise J501 pending.
 ps=power.render()
 for fn in ('0440670201','440670201'):
  if (d/'ECU_Inventario.pretty'/(fn+'.kicad_mod')).exists():
   ps=ps.replace('(property "Footprint" "" (at 48 43 0)',f'(property "Footprint" "ECU_Inventario:{fn}" (at 48 43 0)',1)
   allparts[0][2]='ECU_Inventario:'+fn;break
 edits={rootfile:newroot,d/POWER:ps,d/PROTECT:prot.render(),libfile:lib,table:symtable(table.read_text(encoding='utf-8-sig') if table.exists() else ''),d/'REVISION_APPS_BSE.txt':REPORT+'\nAsignaciones:\n'+'\n'.join(log)+'\n'}
 for f,s in edits.items():
  if f.suffix in ('.kicad_sch','.kicad_sym') or f.name=='sym-lib-table':balanced(s)
 print('Validaciones estructurales OK. Componentes nuevos:',len(allparts));print('\n'.join(log));print('J501 footprint:',allparts[0][2] or 'PENDIENTE importar exacto')
 if a.dry_run:print('Dry run: sin cambios');return
 backup=d/('backup_sensor_safety_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir()
 for f in edits:
  if f.exists():shutil.copy2(f,backup/f.name)
 try:
  for f,s in edits.items():f.write_text(s,encoding='utf-8')
  with (d/'BOM_APPS_BSE.csv').open('w',newline='',encoding='utf-8-sig') as f:
   w=csv.writer(f);w.writerow(['Reference','Value','Footprint','MPN','LCSC','Source','Revision','Assembly']);w.writerows(allparts)
 except Exception:
  for f in edits:
   if (backup/f.name).exists():shutil.copy2(backup/f.name,f)
   elif f.exists():f.unlink()
  raise
 print('Backup:',backup);print('Hojas agregadas:',POWER,PROTECT);print('Leer REVISION_APPS_BSE.txt antes de ERC/F8.')
if __name__=='__main__':main()
