"""Acrescenta um passo ao ATOM · Banco · Scripts (n8n Cloud), roda uma vez e desliga.

Uso: python3 banco_passo.py <passo> <aplicar.sql|-> [conferir.sql]
  * com aplicar.sql: nós "Aplicar <passo>" -> "Conferir <passo>"; depois de rodar, o "Aplicar" fica desativado;
  * com "-" no lugar de aplicar: só um nó de leitura "Leitura <passo>" com o conferir.sql.
O token do webhook e as chaves do n8n ficam no cofre da ATOM (scratchpad), nunca no repositório.
"""
import json
import subprocess
import sys
import time
import urllib.request
import uuid

SP = '/tmp/claude-0/-home-user-Lucas-atom/31b61160-eb4e-5460-aa1e-a1569bc47857/scratchpad'
WF = 'LmwyGvOpxPKm4rrU'
URL = 'https://hsadv.app.n8n.cloud/webhook/atom-banco-scripts'
CRED = {'postgres': {'id': 'lbookMl7yMAJEkpW', 'name': 'Postgres - Espelho AutoJur'}}


def n8n(metodo, caminho, corpo=None):
    args = ['bash', SP + '/exec/n8n.sh', 'cloud', metodo, caminho]
    if corpo is not None:
        f = SP + '/banco/_corpo.json'
        json.dump(corpo, open(f, 'w'))
        args.append(f)
    return json.loads(subprocess.run(args, capture_output=True, text=True).stdout or '{}')


def put(w):
    corpo = {k: w[k] for k in ('name', 'nodes', 'connections')}
    corpo['settings'] = {k: v for k, v in w.get('settings', {}).items()
                         if k in ('executionOrder', 'timezone', 'executionTimeout', 'errorWorkflow', 'callerPolicy',
                                  'saveDataErrorExecution', 'saveDataSuccessExecution', 'saveManualExecutions')}
    r = n8n('PUT', '/workflows/' + WF, corpo)
    if 'id' not in r:
        raise SystemExit('PUT falhou: ' + json.dumps(r)[:400])
    return r


def no(nome, query, x, y, desligado=False):
    n = {'parameters': {'operation': 'executeQuery', 'query': query, 'options': {}}, 'name': nome,
         'type': 'n8n-nodes-base.postgres', 'typeVersion': 2.6, 'executeOnce': True, 'position': [x, y],
         'credentials': CRED, 'id': str(uuid.uuid4())}
    if desligado:
        n['disabled'] = True
    return n


def main():
    passo, aplicar = sys.argv[1], sys.argv[2]
    conferir = open(sys.argv[3]).read() if len(sys.argv) > 3 else None
    w = n8n('GET', '/workflows/' + WF)
    nomes = {n['name'] for n in w['nodes']}
    sw = next(n for n in w['nodes'] if n['name'] == 'Qual passo?')
    import re
    lista = json.loads(re.search(r'(\[.*?\])\.indexOf', sw['parameters']['output']).group(1))
    y = max(n['position'][1] for n in w['nodes']) + 150
    if passo not in lista:
        if aplicar != '-':
            w['nodes'].append(no('Aplicar ' + passo, open(aplicar).read(), 560, y))
            w['nodes'].append(no('Conferir ' + passo, conferir, 820, y))
            w['connections']['Aplicar ' + passo] = {'main': [[{'node': 'Conferir ' + passo, 'type': 'main', 'index': 0}]]}
            destino = 'Aplicar ' + passo
        else:
            w['nodes'].append(no('Leitura ' + passo, conferir, 560, y))
            destino = 'Leitura ' + passo
        lista.append(passo)
        sw['parameters']['numberOutputs'] = len(lista)
        sw['parameters']['output'] = '={{ ' + json.dumps(lista) + '.indexOf($json.query.passo) }}'
        w['connections']['Qual passo?']['main'].append([{'node': destino, 'type': 'main', 'index': 0}])
    else:
        # passo já existe: religa o "Aplicar" (reaplicação explícita) ou só relê
        for n in w['nodes']:
            if n['name'] in ('Aplicar ' + passo,) and aplicar != '-':
                n['parameters']['query'] = open(aplicar).read()
                n.pop('disabled', None)
            if n['name'] in ('Conferir ' + passo, 'Leitura ' + passo) and conferir:
                n['parameters']['query'] = conferir
    put(w)
    n8n('POST', '/workflows/%s/activate' % WF)
    time.sleep(3)
    token = open(SP + '/.atom_banco_token').read().strip()
    req = urllib.request.Request(URL + '?passo=' + passo, method='POST', headers={'x-atom-token': token})
    try:
        resp = urllib.request.urlopen(req, timeout=180).read().decode()
    except Exception as e:  # noqa: BLE001
        resp = 'ERRO: ' + str(getattr(e, 'read', lambda: b'')().decode() or e)
    n8n('POST', '/workflows/%s/deactivate' % WF)
    if aplicar != '-':
        w = n8n('GET', '/workflows/' + WF)
        for n in w['nodes']:
            if n['name'] == 'Aplicar ' + passo:
                n['disabled'] = True
        put(w)
    open('%s/banco/passo_%s.json' % (SP, passo), 'w').write(resp)
    print(resp[:6000])


if __name__ == '__main__':
    main()
