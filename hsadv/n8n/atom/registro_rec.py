"""ATOM · registro completo (plano 08c, passo 1): coletor do livro de auditoria atom_rec.registro.

* VPS · ATOM · REC · Registro · Coletor: a cada 5 min chama atom_rec.coletar() (lê o que é novo nas tabelas do agente,
  sem conteúdo); de hora em hora fotografa os workflows da VPS pela API do próprio n8n e registra cada mudança.
* Cloud · ATOM · Registro · Workflows: a cada 6 horas fotografa os workflows do Cloud (cota de execuções do Cloud).
Cada instância lê só a própria lista, com credencial própria (n8nApi): nenhuma chave passa de um servidor para o outro.

Uso: python3 registro_rec.py           (publica os dois)
"""
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from montar_rec import WF, code, sql, ajustes, carregar_ids, publicar, CRED_PG, COFRE  # noqa: E402

CRED_N8N_VPS = {'n8nApi': {'id': 'nOxkAAgTXFM6UM4U', 'name': 'ATOM · n8n API · VPS (registro)'}}
CRED_N8N_CLOUD = {'n8nApi': {'id': 'eW6hwm9dMgY2N2es', 'name': 'ATOM · n8n API · Cloud (registro)'}}
CRED_PG_CLOUD = {'postgres': {'id': 'lbookMl7yMAJEkpW', 'name': 'Postgres - Espelho AutoJur'}}

MAPEAR = """
// Só o que o registro precisa: id, nome, versão, ativo, arquivado e data. Nada do conteúdo dos workflows.
const lista = ($input.first().json.data || []).map((w) => ({ id: w.id, name: w.name, versionId: w.versionId || null,
  active: w.active === true, isArchived: w.isArchived === true, updatedAt: w.updatedAt || null }));
// Patch ATOM 08c no REC · Agente · Núcleo (VPS): conta as marcas; se o Núcleo for gerado de novo, elas somem.
const nucleo = ($input.first().json.data || []).find((w) => w.id === '6h8pcaxmlHh3wt48');
const nucleo_marcas = nucleo && Array.isArray(nucleo.nodes)
  ? nucleo.nodes.reduce((n, x) => n + JSON.stringify(x.parameters || {}).split('ATOM 08c').length - 1, 0) : null;
return [{ json: { lista, nucleo_marcas } }];"""


def ler_workflows(w, base, cred, pos_y):
    w.no('Listar workflows', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'GET', 'url': base + '/api/v1/workflows?limit=250',
        'authentication': 'predefinedCredentialType', 'nodeCredentialType': 'n8nApi',
        'options': {'timeout': 30000}}, cred=cred, pos=[480, pos_y], retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    w.no('Mapear', 'n8n-nodes-base.code', 2, code(MAPEAR), pos=[720, pos_y])


def coletor(ids):
    w = WF('ATOM · REC · Registro · Coletor', '## ATOM · REC · Registro · Coletor\n\nLivro de auditoria atom_rec.registro '
           '(migração 0007, só acrescenta). A cada 5 min: atom_rec.coletar() lê o que é novo nas tabelas do agente '
           '(mensagens, turnos, ferramentas, protocolos), sem conteúdo. De hora em hora: fotografa os workflows desta VPS '
           'e registra criação, alteração, ativação e arquivamento. Envios, eventos, despachos, números liberados e '
           'configuração entram por gatilho no banco. Gerado por hsadv/n8n/atom/registro_rec.py.')
    w.no('A cada 5 minutos', 'n8n-nodes-base.scheduleTrigger', 1.2,
         {'rule': {'interval': [{'field': 'minutes', 'minutesInterval': 5}]}}, pos=[0, 0])
    w.no('Coletar', 'n8n-nodes-base.postgres', 2.6, sql("select atom_rec.coletar(2000) as coletado;"), cred=CRED_PG,
         pos=[240, 0])
    w.no('De hora em hora', 'n8n-nodes-base.scheduleTrigger', 1.2,
         {'rule': {'interval': [{'field': 'cronExpression', 'expression': '17 * * * *'}]}}, pos=[0, 240])
    ler_workflows(w, 'https://n8n.hsadv.cloud', CRED_N8N_VPS, 240)
    w.no('Registrar workflows', 'n8n-nodes-base.postgres', 2.6,
         sql("select atom_rec.registrar_workflows('vps', $1::jsonb) as resultado;", "[ JSON.stringify($json.lista) ]"),
         cred=CRED_PG, pos=[960, 240])
    w.cadeia('A cada 5 minutos', 'Coletar')
    w.liga('De hora em hora', 'Listar workflows')
    w.no('Conferir o patch do Núcleo', 'n8n-nodes-base.postgres', 2.6, sql("""
select case when $1::int < 12 then atom_rec.registrar('sistema', 'nucleo_sem_marcas_atom', 'workflow', '6h8pcaxmlHh3wt48',
                                                       null, null, 'ATOM · REC · Registro · Coletor', $2, 'falha',
                                                       jsonb_build_object('marcas', $1::int)) end as registro;""",
         "[ $('Mapear').first().json.nucleo_marcas ?? -1, String($execution.id) ]"), cred=CRED_PG, pos=[1200, 240])
    w.cadeia('Listar workflows', 'Mapear', 'Registrar workflows', 'Conferir o patch do Núcleo')
    return w.json(ajustes(ids, 120))


def workflows_cloud():
    w = WF('ATOM · Registro · Workflows', '## ATOM · Registro · Workflows (Cloud)\n\nA cada 6 horas lista os workflows '
           'deste n8n Cloud pela API (credencial própria, só deste servidor) e registra em atom_rec.registro cada '
           'criação, alteração, ativação e arquivamento. Só nomes, versões e datas. Gerado por hsadv/n8n/atom/registro_rec.py.')
    w.no('A cada 6 horas', 'n8n-nodes-base.scheduleTrigger', 1.2,
         {'rule': {'interval': [{'field': 'cronExpression', 'expression': '23 */6 * * *'}]}}, pos=[0, 240])
    ler_workflows(w, 'https://hsadv.app.n8n.cloud', CRED_N8N_CLOUD, 240)
    w.no('Registrar workflows', 'n8n-nodes-base.postgres', 2.6,
         sql("select atom_rec.registrar_workflows('cloud', $1::jsonb) as resultado;", "[ JSON.stringify($json.lista) ]"),
         cred=CRED_PG_CLOUD, pos=[960, 240])
    w.cadeia('A cada 6 horas', 'Listar workflows', 'Mapear', 'Registrar workflows')
    return w.json({'executionOrder': 'v1', 'timezone': 'America/Sao_Paulo', 'executionTimeout': 120,
                   'saveDataErrorExecution': 'all', 'saveDataSuccessExecution': 'none', 'saveManualExecutions': False,
                   'callerPolicy': 'workflowsFromSameOwner'})


def cloud(metodo, caminho, corpo=None):
    args = ['bash', os.path.join(COFRE, 'exec', 'n8n.sh'), 'cloud', metodo, caminho]
    if corpo is not None:
        f = os.path.join(COFRE, 'banco', '_wf_cloud.json')
        json.dump(corpo, open(f, 'w'))
        args.append(f)
    return json.loads(subprocess.run(args, capture_output=True, text=True).stdout or '{}')


def publicar_cloud(ids):
    wf = workflows_cloud()
    if ids.get('registro_cloud'):
        r = cloud('PUT', '/workflows/' + ids['registro_cloud'], wf)
    else:
        r = cloud('POST', '/workflows', wf)
        if r.get('id'):
            ids['registro_cloud'] = r['id']
            json.dump(ids, open(os.path.join(AQUI, 'ids.json'), 'w'), indent=2)
    if not r.get('id'):
        print('FALHOU registro_cloud', json.dumps(r, ensure_ascii=False)[:600])
        return
    with open(os.path.join(AQUI, r['id'] + '__ATOM_Registro_Workflows_cloud.json'), 'w') as f:
        json.dump({k: r.get(k) for k in ('id', 'name', 'nodes', 'connections', 'settings')}, f, ensure_ascii=False, indent=1)
    print('ok registro_cloud', r['id'], r.get('active'))


GERADORES = [('registro', coletor)]

if __name__ == '__main__':
    ids = carregar_ids()
    publicar('registro', coletor(ids), ids)
    publicar_cloud(ids)
