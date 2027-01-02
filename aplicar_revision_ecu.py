#!/usr/bin/env python3
"""Aplicar archivos de la revisión ECU, con comprobación previa y copia de seguridad."""
import argparse, pathlib, hashlib, json, shutil, datetime, sys, os

def checksum(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() if p.is_file() else None

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',required=True,help='Raíz de Formuna-SAE-UTN-FRBA o carpeta PCB/ECU_FSAE')
    g=ap.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true',help='Solo verificar (por defecto)')
    g.add_argument('--apply',action='store_true',help='Aplicar después de verificar y crear respaldo')
    a=ap.parse_args()
    here=pathlib.Path(__file__).resolve().parent
    root=pathlib.Path(a.repo).expanduser().resolve()
    target=root/'PCB'/'ECU_FSAE' if (root/'PCB'/'ECU_FSAE').is_dir() else root
    if not (target/'ECU_FSAE.kicad_sch').is_file():
        sys.exit('ERROR: no se encuentra ECU_FSAE.kicad_sch en la carpeta indicada.')
    manifest=json.loads((here/'manifest.json').read_text())
    todo=[];bad=[]
    for name,meta in manifest['files'].items():
        src=here/'archivos'/name; dst=target/name
        if checksum(src)!=meta['new']:
            bad.append(f'{name}: paquete dañado o modificado');continue
        current=checksum(dst)
        if current==meta['new']:print(f'YA APLICADO {name}');continue
        if current!=meta['original']:
            bad.append(f'{name}: la versión local no coincide con la base revisada');continue
        todo.append(name);print(f'OK {name}')
    if bad:
        print('\nCANCELADO: no se ha modificado ningún archivo. Guardar cambios locales y revisar diferencias:')
        for b in bad:print(' - '+b)
        return 1
    if not todo:
        print('La revisión ya está aplicada.');return 0
    if not a.apply:
        print(f'CHECK OK: {len(todo)} archivos listos. Repetir con --apply para aplicar.');return 0
    backup=target.parent/('ECU_FSAE_backup_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for name in todo:
        if (target/name).is_file():shutil.copy2(target/name,backup/name)
    wrote=[]
    try:
        for name in todo:
            tmp=target/('.ecu_tmp_'+name)
            shutil.copy2(here/'archivos'/name,tmp);os.replace(tmp,target/name)
            wrote.append(name)
            if checksum(target/name)!=manifest['files'][name]['new']:raise RuntimeError('Verificación falló: '+name)
    except Exception as err:
        for name in wrote:
            if (backup/name).exists():shutil.copy2(backup/name,target/name)
            else:(target/name).unlink(missing_ok=True)
        print('Error; archivos restaurados:',err);return 2
    print('APLICADO. Respaldo:',backup)
    print('Abrir el esquemático KiCad y revisar ERC. No actualizar PCB ni fabricar sin validación.')
    return 0
if __name__=='__main__':sys.exit(main())
