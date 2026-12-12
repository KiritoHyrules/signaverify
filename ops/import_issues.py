"""Dry-run por defecto; --apply requiere autorización y gh CLI autenticado.
Crea etiquetas/Issues ausentes. No modifica issues existentes ni asigna usuarios inventados.
"""
import argparse,json,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGET='KiritoHyrules/signaverify'
def gh(*args):return subprocess.check_output(['gh',*args],text=True,encoding='utf-8')
def body(c):
    return '\n'.join([f"Frente: {c['owner']} | prioridad: {c['priority']}",f"Dependencias de inicio: {', '.join(c['depends_on']) or 'ninguna'}",f"Dependencias de cierre: {', '.join(c.get('completion_requires',[])) or 'ninguna'}",f"Alcance: {c['scope']}",f"Archivos: {c['files']}",f"Aceptación: {c['acceptance']}","DoD: PR, pruebas, revisión, merge, evidencia y handoff. Consultar AGENTS.md."])
def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--apply',action='store_true',help=f'Importar solo en {TARGET} público con main; requiere sesión autorizada');a=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',a.repo):raise SystemExit('OWNER/REPO inválido')
    cards=json.loads((ROOT/'ops/issues.json').read_text(encoding='utf-8'))
    if not a.apply:
        for c in cards:print(f"[{c['id']}] {c['title']} ({c['owner']}, {c['priority']}, {c['status']})")
        print('DRY RUN: ninguna acción remota.');return
    if a.repo!=TARGET:raise SystemExit(f'--apply solo admite {TARGET}')
    repo=json.loads(gh('repo','view',a.repo,'--json','visibility,nameWithOwner,defaultBranchRef'))
    if (repo.get('nameWithOwner'),repo.get('visibility'),(repo.get('defaultBranchRef') or {}).get('name'))!=(TARGET,'PUBLIC','main'):
        raise SystemExit('Destino remoto incompatible: se requiere el repositorio público autorizado con main')
    issues=json.loads(gh('issue','list','--repo',a.repo,'--state','all','--limit','1000','--json','title,number'))
    if len(issues)>=1000:raise SystemExit('Demasiados issues para verificar idempotencia: auditar manualmente')
    by_prefix={}
    for c in cards:
        prefix=f"[{c['id']}]"
        matches=[i for i in issues if i['title']==prefix or i['title'].startswith(prefix+' ')]
        if len(matches)>1:raise SystemExit(f'Duplicados: {prefix}')
        if matches:by_prefix[prefix]=matches[0]['number']
    labels=json.loads(gh('label','list','--repo',a.repo,'--limit','1000','--json','name'))
    existing={x['name'] for x in labels}
    wanted={f'status:{x}' for x in ['backlog','ready','in-progress','review','done']}|{'blocked','P0','P1','P2','I1','I2','I3'}
    for l in sorted(wanted-existing):gh('label','create',l,'--repo',a.repo,'--color','888888')
    for c in cards:
        prefix=f"[{c['id']}]"
        if prefix in by_prefix:print(f"EXISTE {prefix} #{by_prefix[prefix]}");continue
        print(gh('issue','create','--repo',a.repo,'--title',f"{prefix} {c['title']}",'--body',body(c),'--label',f"status:{c['status']},{c['priority']},{c['owner']}").strip())
if __name__=='__main__':main()
