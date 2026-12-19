#!/usr/bin/env python3
"""Actualiza una COPIA de ECU_FSAE (KiCad 8). Python 3.9+, sin dependencias.
Uso: python actualizar_ecu.py ruta/a/Formuna-SAE-UTN-FRBA/PCB/ECU_FSAE
"""
import argparse, hashlib, pathlib, re, shutil, uuid, math
P=pathlib.Path
EXPECTED={'telemetria.kicad_sch':'9ebb7e29c2ffe105db0cf323dd5ac443c4ea8919','untitled.kicad_sch':'429f72dac4aa40712c1459db4b9863f854ea5670'}
LIB='ECU_Inventario'
DRAW={4:'https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/347/34792/347920041_sd.pdf',8:'https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/347/34792/347920041_sd.pdf',12:'https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/348/34825/348250125_sd.pdf'}
MPN={4:'0347920041',8:'0347928080',12:'0348250125'}
HOUSING={4:'0347910041',8:'0347910080',12:'0348240125'}

def uid(): return str(uuid.uuid4())
def num(x): return f'{x:.6f}'.rstrip('0').rstrip('.') if x else '0'
def prop(b,k):
 m=re.search(r'\(property "'+re.escape(k)+r'" "([^"\n]*)"',b);return m.group(1) if m else None
def setprop(b,k,v):
 pat=r'(\(property "'+re.escape(k)+r'" ")[^"\n]*(")'
 if re.search(pat,b): return re.sub(pat,lambda m:m[1]+v+m[2],b,count=1)
 # Insert custom field before first instance pin or instances block.
 pos=re.search(r'^\t\t\((?:pin "|instances\b)',b,re.M)
 if not pos: raise ValueError('No field insertion point')
 at=re.search(r'\(at ([\d.-]+) ([\d.-]+) ',b)
 return b[:pos.start()]+f'\t\t(property "{k}" "{v}" (at {at[1]} {at[2]} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'+b[pos.start():]

def blocks(s,indent,tag):
 return list(re.finditer(r'^'+ '\t'*indent+r'\('+tag+r'[\s\S]*?^'+'\t'*indent+r'\)',s,re.M))
def replace_spans(s,edits):
 for a,b,v in sorted(edits,reverse=True): s=s[:a]+v+s[b:]
 return s

def check_balanced(s):
 depth=0; quoted=False; escape=False
 for ch in s:
  if quoted:
   if escape: escape=False
   elif ch=='\\': escape=True
   elif ch=='"': quoted=False
  elif ch=='"': quoted=True
  elif ch=='(': depth+=1
  elif ch==')':
   depth-=1
   if depth<0: raise ValueError('Parentesis invalido')
 if depth or quoted: raise ValueError('S-expression incompleta')

def custom_symbol(old,n,old_n,newname,existing):
 # Original pin positions and drawing retained; extend towards last pin.
 orig=old.split('"')[1]; short=orig.split(':')[-1]
 b=old.replace('"'+orig+'"','"'+LIB+':'+newname+'"',1).replace('"'+short+'_','"'+newname+'_')
 b=setprop(b,'Reference','J');b=setprop(b,'Value',newname);b=setprop(b,'Footprint',LIB+':'+MPN[n]);b=setprop(b,'Datasheet',DRAW[n]);b=setprop(b,'Description',f'Molex Mini50 {n} vias; numeracion original conservada')
 b=setprop(b,'ki_fp_filters',LIB+':*')
 pinlist=re.findall(r'\(pin passive line\s*\(at ([\d.-]+) ([\d.-]+) ([\d.-]+)\)[\s\S]*?\(number "(\d+)"',b)
 assert len(pinlist)==old_n,(orig,pinlist)
 x,y,angle,pin=max(pinlist,key=lambda p:int(p[3])); x,y=float(x),float(y)
 assert float(angle)==0 and x==-5.08
 extra=[]
 for i in range(old_n+1,n+1):
  yy=y-2.54*(i-old_n)
  extra.append((i,x,yy))
  item=f'''\n\t\t\t\t(arc (start 0 {num(yy+.508)}) (mid -0.5058 {num(yy)}) (end 0 {num(yy-.508)}) (stroke (width 0.1524) (type default)) (fill (type none)))
\t\t\t\t(polyline (pts (xy -1.27 {num(yy)}) (xy -0.508 {num(yy)})) (stroke (width 0.1524) (type default)) (fill (type none)))
\t\t\t\t(pin passive line (at -5.08 {num(yy)} 0) (length 3.81) (name "NC" (effects (font (size 1.27 1.27)))) (number "{i}" (effects (font (size 1.27 1.27)))))'''
  at=b.rfind('\n\t\t\t)');assert at>0;b=b[:at]+item+b[at:]
 if old_n==6: b=b.replace('(end 8.89 -10.16)','(end 8.89 -15.24)',1)
 existing[newname]=b.replace('"'+LIB+':'+newname+'"','"'+newname+'"',1)
 return b,extra

def connector_specs(filename):
 if filename.startswith('telemetria'):
  return {'APPS 552-99-010':(8,6,'APPS 552-99-010','J1','Mini50_APPS_8'), 'Pressure Sensor Fluid PSS-250R':(4,3,'BSE PSS-250R','J2','Mini50_BSE_4'),'Shutdown pins':(4,4,'Shutdown pins','J3',None),'LoRa1278':(12,12,'LoRa1278','J6',None)}
 return {'J4':(4,2,'CAN conector J4','J4','Mini50_CAN_4'),'J5':(4,2,'CAN conector J5','J5','Mini50_CAN_4')}

BASIC={
 '120':('C17437','0805','0805W8F1200T5E'), '1k':('C21190','0603','0603WAF1001T5E'), '10k':('C25804','0603','0603WAF1002T5E'), '220':('C22962','0603','0603WAF2200T5E'), '0,1uF':('C14663','0603','CC0603KRX7R9BB104'), '22pF':('C1555','0402','0402CG220J500NT'), '10uF':('C15850','0805','CL21A106KAYNNNE')}

def transform(s,filename,library):
 specs=connector_specs(filename);libblocks={m[0].split('"')[1]:m for m in blocks(s,2,'symbol "')};edits=[];nc=[];done=[];created={};report=[]
 for m in blocks(s,1,'symbol\n'):
  b=m[0];ref=prop(b,'Reference');val=prop(b,'Value');lid=re.search(r'\(lib_id "([^"]+)"',b)[1]
  key=val if filename.startswith('telemetria') else ref
  if key in specs:
   n,old_n,description,newref,custom=specs[key]; assert lid.startswith('Connector:');assert key not in done,(filename,key,'conector duplicado');assert lid in libblocks,(filename,lid);assert len(re.findall(r'\(pin passive line\s*\(at ',libblocks[lid][0]))==old_n,(filename,key,'cantidad de pines distinta');done.append(key)
   if custom:
    if lid not in created:
     lm=libblocks[lid];newlib,extra=custom_symbol(lm[0],n,old_n,custom,library);edits.append((lm.start(),lm.end(),newlib));created[lid]=extra
    extra=created[lid];b=b.replace('(lib_id "'+lid+'")','(lib_id "'+LIB+':'+custom+'")',1)
    a=re.search(r'\(at ([\d.-]+) ([\d.-]+) ([\d.-]+)\)',b);sx,sy,angle=map(float,a.groups());assert angle in (0,180) and '(mirror ' not in b
    for i,px,py in extra:
     sign=1 if angle==0 else -1; xx,yy=round(sx+sign*px,6),round(sy-sign*py,6)
     # Do not place NC at a pre-existing wire, junction, label, or NC.
     for tag in ('wire','junction','no_connect','label','global_label','hierarchical_label'):
      for ob in blocks(s,1,tag+r'\b'):
       pts=[tuple(map(float,p)) for p in re.findall(r'\((?:xy|at) ([\d.-]+) ([\d.-]+)',ob[0])]
       if tag=='wire' and len(pts)==2:
        (x1,y1),(x2,y2)=pts
        if min(x1,x2)-1e-6<=xx<=max(x1,x2)+1e-6 and min(y1,y2)-1e-6<=yy<=max(y1,y2)+1e-6 and abs((xx-x1)*(y2-y1)-(yy-y1)*(x2-x1))<1e-6: raise ValueError(f'NC sobre cable {newref}:{i}')
       elif any(abs(xx-x)<1e-6 and abs(yy-y)<1e-6 for x,y in pts): raise ValueError(f'NC ocupado {newref}:{i}')
     nc.append(f'\t(no_connect (at {num(xx)} {num(yy)}) (uuid "{uid()}"))\n')
     pos=b.index('\t\t(instances');b=b[:pos]+f'\t\t(pin "{i}" (uuid "{uid()}"))\n'+b[pos:]
   b=setprop(b,'Reference',newref);b=re.sub(r'\(reference "'+re.escape(ref)+r'"\)',f'(reference "{newref}")',b)
   b=setprop(b,'Value',description);b=setprop(b,'Footprint',LIB+':'+MPN[n]);b=setprop(b,'Datasheet',DRAW[n]);b=setprop(b,'MPN',MPN[n]);b=setprop(b,'Housing',HOUSING[n]);b=setprop(b,'Montaje','Manual - inventario');b=setprop(b,'Estado','Footprint preliminar; validar IP67 y polarizacion')
   report.append(f'{newref}: {description}: {MPN[n]} ({old_n}/{n} vias originales)')
  elif filename.startswith('untitled') and lid in ('Device:R','Device:C') and val in BASIC and ref!='C16':
   code,size,part=BASIC[val];package=('R' if lid=='Device:R' else 'C');dims={'0402':'1005','0603':'1608','0805':'2012'}[size];fp=f'{"Resistor" if package=="R" else "Capacitor"}_SMD:{package}_{size}_{dims}Metric';b=setprop(b,'Footprint',fp);b=setprop(b,'LCSC',code);b=setprop(b,'MPN',part);b=setprop(b,'Montaje','JLCPCB Basic');report.append(f'{ref}: {val} {code} {fp}')
  elif filename.startswith('untitled') and lid=='Interface_CAN_LIN:TJA1042T-3':
   b=setprop(b,'MPN','TJA1042T/3/1J');b=setprop(b,'Montaje','Manual - inventario');report.append(f'{ref}: TJA1042T/3/1J')
  if b!=m[0]:edits.append((m.start(),m.end(),b))
 assert set(done)==set(specs),(filename,done)
 s=replace_spans(s,edits);idx=s.rfind('\n)');assert idx>0;s=s[:idx]+'\n'+''.join(nc)+s[idx:];check_balanced(s);return s,report

def footprint(n):
 # Connector mating-side top view, drawing SD-34792-001 / SD-34825-001.
 # Use drop-in locating holes 2.55 mm; verify fit on actual parts.
 if n==12:
  pins=[(1,0,0),(2,2,0),(3,12,0),(4,14,0)]+[(5+i,2*i,2.2) for i in range(8)]
  right=14;peg_y=4.75;body_y0=-6.2;body_y1=7.0
 else:
  pins=[(i+1,2*i,0) for i in range(n)];right=2*(n-1);peg_y=2.55;body_y0=-5.6;body_y1=5.4
 left=-4.75;end=right+4.75;mid=right/2;part=MPN[n]
 f=[f'(footprint "{part}" (version 20240108) (generator pcbnew) (layer "F.Cu")',f' (descr "Molex Mini50 {n} way; PRELIMINARY - verify mechanical drawing and post fit")',' (attr through_hole)',f' (fp_text reference "REF**" (at {mid} {body_y0-1.5}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',f' (fp_text value "{part}" (at {mid} {body_y1+1.5}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
 for layer,width,margin in [('F.Fab',.1,0),('F.SilkS',.12,.2),('F.CrtYd',.05,.5)]:
  f.append(f' (fp_rect (start {num(left-margin)} {num(body_y0-margin)}) (end {num(end+margin)} {num(body_y1+margin)}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))')
 f.append(' (fp_circle (center 0 -1.6) (end 0.25 -1.6) (stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS"))')
 for i,x,y in pins:f.append(f' (pad "{i}" thru_hole {"rect" if i==1 else "circle"} (at {x} {y}) (size 1.65 1.65) (drill 1.0) (layers "*.Cu" "*.Mask"))')
 for x in [-2.85,right+2.85]:f.append(f' (pad "" np_thru_hole circle (at {x} {peg_y}) (size 2.55 2.55) (drill 2.55) (layers "*.Cu" "*.Mask"))')
 f.append(')');out='\n'.join(f)+'\n';check_balanced(out);return out

def table(path,kind,uri):
 tag=kind+'-lib-table';row=f' (lib (name "{LIB}")(type "KiCad")(uri "{uri}")(options "")(descr "Inventario ECU - preliminar"))\n'
 if path.exists():
  s=path.read_text(encoding='utf-8');assert f'(name "{LIB}")' not in s;pos=s.rfind(')');s=s[:pos]+row+s[pos:]
 else:s=f'({tag}\n (version 7)\n'+row+')\n'
 check_balanced(s);path.write_text(s,encoding='utf-8')

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=P);ap.add_argument('--output',type=P);ap.add_argument('--allow-version-mismatch',action='store_true',help='Permite intentar la transformacion de otra revision, conservando las comprobaciones estructurales');args=ap.parse_args();src=args.source.resolve();dst=(args.output or src.with_name(src.name+'_inventario')).resolve()
 if dst.exists():raise SystemExit(f'La carpeta de salida ya existe: {dst}')
 if dst==src or src in dst.parents:raise SystemExit('La salida debe estar fuera del original')
 library={};changed={};report=[]
 for name,sha in EXPECTED.items():
  raw=(src/name).read_bytes();actual=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
  # Git on Windows may check out CRLF; normalize only if expected matches.
  if actual!=sha:
   raw=raw.replace(b'\r\n',b'\n');actual=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
  if actual!=sha:
   if not args.allow_version_mismatch:raise SystemExit(f'{name}: version diferente a la revisada ({actual}); no se modifico nada')
   msg=f'ADVERTENCIA: {name}: revision local {actual}, esperada {sha}; revisar diferencias y ERC.';print(msg);report.append(msg)
  try:
   changed[name],r=transform(raw.decode('utf-8'),name,library);report.extend(r)
  except (AssertionError,ValueError,KeyError,IndexError,AttributeError) as e:
   raise SystemExit(f'{name}: estructura incompatible: {e!r}. No se modifico nada.') from e
 shutil.copytree(src,dst,ignore=shutil.ignore_patterns('*-backups','*.lck','~*','*.kicad_prl'))
 for name,s in changed.items():(dst/name).write_text(s,encoding='utf-8')
 sym='(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+'\n'.join(library.values())+'\n)\n';check_balanced(sym);(dst/(LIB+'.kicad_sym')).write_text(sym,encoding='utf-8')
 pretty=dst/(LIB+'.pretty');pretty.mkdir()
 for n in (4,8,12):(pretty/(MPN[n]+'.kicad_mod')).write_text(footprint(n),encoding='utf-8')
 table(dst/'sym-lib-table','sym','${KIPRJMOD}/'+LIB+'.kicad_sym');table(dst/'fp-lib-table','fp','${KIPRJMOD}/'+LIB+'.pretty')
 (dst/'CAMBIOS_INVENTARIO.txt').write_text('\n'.join(report)+'\n\nNO FABRICAR: validar footprints, ERC, IP67, pinout del arnes, CAN y alimentaciones. C16 y C6 sin sustitucion: verificar ESR.\n',encoding='utf-8')
 print('\n'.join(report));print('Proyecto generado:',dst)
if __name__=='__main__':main()
