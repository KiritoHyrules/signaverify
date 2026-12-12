"""Validación estática de semilla, no del producto."""
import argparse,ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def check(bootstrap=False):
    required=['AGENTS.md','PROJECT_SPEC.md','KANBAN.md','README.md','requirements.txt','PROMPT_BOOTSTRAP.md','contracts/COMMON.md','docs/EXPERIMENTO.md','docs/COLAB_CRISP_MLQ.md','docs/OPERACION.md','docs/QA_RELEASE.md','docs/TRAZABILIDAD.md','docs/FUENTES.md','docs/ACADEMICO.md','docs/DEPENDENCIAS.md','docs/DECISIONES.md','docs/ONBOARDING.md','docs/CRISP_Q_MATRIX.md','docs/CONTINUIDAD_AGENTES.md']
    for p in required: assert (ROOT/p).is_file(),p
    cards=load('ops/issues.json'); ids={c['id'] for c in cards}; assert len(ids)==len(cards)
    byid={c['id']:c for c in cards}
    if bootstrap:
        assert len(cards)==19
        expected={'P00':'I3','R00':'I3','R01':'I1','X01':'I1'}
        for c in cards:
            role=expected.get(c['id'],{'A':'I1','B':'I3','C':'I2','D':'I2'}.get(c['id'][0]))
            assert role==c['owner'], f'propiedad incorrecta: {c["id"]}'
    visited=set(); active=set()
    def visit(i):
        assert i not in active, f'ciclo {i}'
        if i in visited:return
        active.add(i)
        for d in byid[i]['depends_on']+byid[i].get('completion_requires',[]):
            assert d in ids, d
            visit(d)
        active.remove(i);visited.add(i)
    for c in cards:
        assert c['owner'] in ['I1','I2','I3'] and c['priority'] in ['P0','P1','P2']
        assert c['scope'] and c['acceptance'] and c['files']
        assert c['id'] in (ROOT/'KANBAN.md').read_text(encoding='utf-8')
        visit(c['id'])
    cfg=load('contracts/config.json');assert sum(cfg['split_writers'].values())==cfg['expected_writers'];assert cfg['references_per_writer']<cfg['expected_genuine_per_writer'];assert cfg['positive_label']==1
    n=load('notebooks/G4_CRISP_MLQ.ipynb');assert n['nbformat']==4
    sections=' '.join(''.join(c['source']) for c in n['cells'] if c['cell_type']=='markdown')
    for k in range(1,7):assert f'## {k}.' in sections
    for c in n['cells']:
        if c['cell_type']=='code':
            ast.parse(''.join(c['source']))
            if bootstrap: assert not c.get('outputs'), 'seed must not contain outputs'
    print(f'OK seed: {len(cards)} tarjetas, DAG acíclico, config y notebook válidos '+ (' (sin outputs)' if bootstrap else ''))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bootstrap',action='store_true');check(p.parse_args().bootstrap)
