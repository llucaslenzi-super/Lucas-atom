"""Troca a chave pública do Datajud (CNJ) nos workflows do n8n Cloud, sem mexer em mais nada (plano 08d, 15/12/2026).

O CNJ invalidou a chave antiga; a nova é a publicada em datajud-wiki.cnj.jus.br/api-publica/acesso. As duas ficam no cofre
da ATOM (scratchpad), nunca no repositório. O script:
  1. lista os workflows do Cloud e acha os nós que contêm a chave antiga;
  2. guarda o JSON de cada um (cópia completa no cofre; no repositório, cópia com as chaves trocadas por <chave>);
  3. troca só o texto da chave, confere que os nós diferem só nisso e grava (PUT), mantendo ativo/inativo;
  4. lê de novo e confere. Nenhum workflow é executado.

Uso: python3 datajud_chave.py [--aplicar]      (sem --aplicar, só mostra o que trocaria)
"""
import datetime
import json
import os
import subprocess
import sys

COFRE = '/tmp/claude-0/-home-user-Lucas-atom/31b61160-eb4e-5460-aa1e-a1569bc47857/scratchpad'
AQUI = os.path.dirname(os.path.abspath(__file__))
BACKUP = os.path.join(os.path.dirname(AQUI), 'backup-datajud')


def api(metodo, caminho, corpo=None):
    cmd = ['bash', os.path.join(COFRE, 'exec', 'n8n.sh'), 'cloud', metodo, caminho]
    if corpo is not None:
        arq = os.path.join(COFRE, 'banco', '_datajud.json')
        json.dump(corpo, open(arq, 'w'), ensure_ascii=False)
        cmd.append(arq)
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    return json.loads(out or '{}')


def main():
    aplicar = '--aplicar' in sys.argv
    velha = json.load(open(os.path.join(COFRE, 'cwf', 'vJjCLdjh4A0srmoL.json')))
    velha = next(n for n in velha['nodes'] if n['name'] == 'Consultar Datajud')['parameters']['headerParameters']['parameters'][0]['value']
    velha = velha.split()[1]
    nova = open(os.path.join(COFRE, '.datajud_publica')).read().strip().split()[1]
    assert velha != nova and len(nova) > 40
    alvos = [w for w in api('GET', '/workflows?limit=250')['data'] if velha in json.dumps(w['nodes'])]
    dia = datetime.date.today().isoformat()
    os.makedirs(BACKUP, exist_ok=True)
    os.makedirs(os.path.join(COFRE, 'backup-datajud'), exist_ok=True)
    resultado = []
    for resumo in alvos:
        w = api('GET', '/workflows/' + resumo['id'])
        nos = [n['name'] for n in w['nodes'] if velha in json.dumps(n)]
        item = {'id': w['id'], 'nome': w['name'], 'ativo': w['active'], 'nos': nos, 'arquivado': w.get('isArchived') is True}
        if item['arquivado']:
            resultado.append(item)  # arquivado pelo Dr. Fábio: o n8n não deixa alterar, e ele não roda
            continue
        if aplicar:
            texto = json.dumps(w, ensure_ascii=False)
            open(os.path.join(COFRE, 'backup-datajud', f'{dia}__{w["id"]}.json'), 'w').write(texto)
            open(os.path.join(BACKUP, f'{dia}__{w["id"]}.json'), 'w').write(
                json.dumps(json.loads(texto.replace(velha, '<chave_antiga>')), ensure_ascii=False, indent=1))
            novos = json.loads(json.dumps(w['nodes'], ensure_ascii=False).replace(velha, nova))
            # Os nós precisam ser iguais aos de antes, salvo a chave.
            assert json.dumps(novos, ensure_ascii=False).replace(nova, velha) == json.dumps(w['nodes'], ensure_ascii=False)
            corpo = {'name': w['name'], 'nodes': novos, 'connections': w['connections'],
                     'settings': {k: v for k, v in w.get('settings', {}).items()
                                  if k in ('executionOrder', 'timezone', 'executionTimeout', 'errorWorkflow', 'callerPolicy',
                                           'saveDataErrorExecution', 'saveDataSuccessExecution', 'saveManualExecutions',
                                           'saveExecutionProgress')}}
            r = api('PUT', '/workflows/' + w['id'], corpo)
            if 'id' not in r:
                raise SystemExit('PUT falhou em ' + w['name'] + ': ' + json.dumps(r)[:300])
            if w['active'] and not r.get('active'):
                api('POST', '/workflows/' + w['id'] + '/activate')
            d = api('GET', '/workflows/' + w['id'])
            s = json.dumps(d['nodes'])
            item.update({'depois_ativo': d['active'], 'chave_antiga_ainda': velha in s,
                         'nos_com_a_nova': [n['name'] for n in d['nodes'] if nova in json.dumps(n)]})
        resultado.append(item)
    print(json.dumps(resultado, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
