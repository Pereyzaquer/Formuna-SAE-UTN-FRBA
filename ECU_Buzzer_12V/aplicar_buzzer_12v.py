#!/usr/bin/env python3
"""Incorpora el buzzer de 12 V a la ECU, sin sobrescribir una revisión distinta."""
import argparse, pathlib, hashlib, json, shutil, datetime, sys, os

def checksum(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() if p.is_file() else None

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',default='.',help='Raíz del repositorio o carpeta del proyecto KiCad')
    g=ap.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true',help='Solo verificar (por defecto)')
    g.add_argument('--apply',action='store_true',help='Aplicar después de verificar y respaldar')
    a=ap.parse_args()
    here=pathlib.Path(__file__).resolve().parent
    root=pathlib.Path(a.repo).expanduser().resolve()
    target=root/'PCB'/'ECU_FSAE' if (root/'PCB'/'ECU_FSAE'/'ECU_FSAE.kicad_sch').is_file() else root
    if not (target/'ECU_FSAE.kicad_sch').is_file():
        sys.exit('ERROR: no se encuentra ECU_FSAE.kicad_sch. Usar --repo con la carpeta exacta del proyecto. No elegir backups ni .history.')
    print('Proyecto:', target)
    manifest=json.loads((here/'manifest.json').read_text(encoding='utf-8'))
    todo=[];bad=[]
    for name,meta in manifest['files'].items():
        src=here/'archivos'/name; dst=target/name
        if checksum(src)!=meta['new']:
            bad.append(f'{name}: paquete dañado o modificado');continue
        if dst.exists() and not dst.is_file():
            bad.append(f'{name}: no es un archivo regular');continue
        current=checksum(dst)
        if current==meta['new']:
            print(f'YA APLICADO {name}');continue
        if current not in (meta['original'],meta['previous']):
            bad.append(f'{name}: la versión local no coincide con la base revisada');continue
        todo.append(name);print(('CREAR ' if current is None else 'MODIFICAR ')+name)
    if bad:
        print('\nCANCELADO: no se ha modificado ningún archivo.')
        for b in bad:print(' - '+b)
        print('La base es ecu/schematic-pinout revisada el 02/01/2027 o el paquete de buzzer anterior. No forzar si hay cambios locales.')
        return 1
    if not todo:
        print('La revisión de buzzer de 12 V ya está aplicada.');return 0
    if not a.apply:
        print(f'CHECK OK: {len(todo)} archivos listos. Repetir con --apply para aplicar.');return 0
    backup=target.parent/('ECU_FSAE_backup_buzzer12_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for name in todo:
        if (target/name).is_file():shutil.copy2(target/name,backup/name)
    wrote=[]
    try:
        for name in sorted(todo,key=lambda n:manifest['files'][n]['new'] is None):
            meta=manifest['files'][name]
            if meta['new'] is None:
                (target/name).unlink()
            else:
                tmp=target/('.ecu_tmp_'+name)
                shutil.copy2(here/'archivos'/name,tmp);os.replace(tmp,target/name)
            wrote.append(name)
            if checksum(target/name)!=meta['new']:raise RuntimeError('Verificación falló: '+name)
    except Exception as err:
        for name in reversed(wrote):
            if (backup/name).exists():shutil.copy2(backup/name,target/name)
            else:(target/name).unlink(missing_ok=True)
        for name in todo:(target/('.ecu_tmp_'+name)).unlink(missing_ok=True)
        print('Error; archivos restaurados:',err);return 2
    print('APLICADO. Respaldo:',backup)
    print('Abrir KiCad y revisar las cinco hojas. No fabricar sin resolver ERC y validar protecciones.')
    return 0
if __name__=='__main__':sys.exit(main())
