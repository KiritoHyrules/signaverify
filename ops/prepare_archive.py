"""Extrae ZIP local autorizado a directorio nuevo; sin acceso remoto ni sobrescritura."""
import argparse,hashlib,shutil,stat,zipfile
from pathlib import Path,PurePosixPath

def extract(archive,destination):
    archive=Path(archive);destination=Path(destination)
    if destination.exists(): raise ValueError('Destino debe ser nuevo')
    if not archive.is_file(): raise FileNotFoundError(archive)
    with zipfile.ZipFile(archive) as z:
        seen=set()
        for item in z.infolist():
            raw=item.filename; p=PurePosixPath(raw)
            if not raw or '\\' in raw or ':' in raw or p.is_absolute() or '..' in p.parts or not p.parts:
                raise ValueError(f'Ruta ZIP insegura: {raw!r}')
            if stat.S_ISLNK(item.external_attr>>16): raise ValueError('No se permiten enlaces simbólicos')
            canonical='/'.join(p.parts).casefold()
            if canonical in seen: raise ValueError(f'Entrada duplicada: {raw!r}')
            seen.add(canonical)
        total=sum(i.file_size for i in z.infolist())
        destination.parent.mkdir(parents=True,exist_ok=True)
        if total>shutil.disk_usage(destination.parent).free: raise OSError('Espacio insuficiente')
        destination.mkdir(exist_ok=False)
        try:
            for i in z.infolist():
                p=destination.joinpath(*PurePosixPath(i.filename).parts)
                if i.is_dir(): p.mkdir(parents=True,exist_ok=True);continue
                p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as source,p.open('xb') as target: shutil.copyfileobj(source,target)
        except BaseException:
            shutil.rmtree(destination);raise
    with archive.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    print(f'ZIP SHA256={digest}; entradas={len(seen)}; bytes extraídos={total}; verificar auditoría CEDAR')

def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('destination');a=p.parse_args();extract(a.archive,a.destination)
if __name__=='__main__':main()
