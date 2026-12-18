"""ATOM · Carrega a planilha de datas de nascimento do escritório em atom_rec.nascimento_complementar.

Uso:
  python3 carga_nascimento.py <planilha.xlsx|.csv>             só lê e confere o arquivo (nada é enviado)
  python3 carga_nascimento.py <planilha.xlsx|.csv> --carregar  envia ao banco pelo ATOM · Banco · Scripts

Colunas da planilha (a primeira linha é o cabeçalho; a ordem não importa):
  codigo      código da pessoa no AutoJur (preferido)
  cpf         CPF, usado quando não há código
  nome        nome completo, só para conferência (o primeiro nome tem de bater com o cadastro)
  nascimento  data de nascimento, DD/MM/AAAA (ou célula de data do Excel)

Cuidados: a planilha nunca entra no repositório; as linhas vão só no corpo do pedido HTTPS e o workflow roda sem
guardar execução. O SQL é fixo (db/atom_rec/carga_nascimento.sql). A saída traz só contagens e números de linha.
"""
import csv
import datetime
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request

import banco_passo as bp

AQUI = os.path.dirname(os.path.abspath(__file__))
SQL = os.path.join(AQUI, '..', '..', 'db', 'atom_rec', 'carga_nascimento.sql')
PASSO = 'carga_nascimento'
NO = 'Carga nascimento'
SEM_GUARDAR = {'saveDataSuccessExecution': 'none', 'saveDataErrorExecution': 'none', 'saveManualExecutions': False}
PADRAO_GUARDAR = {'saveDataSuccessExecution': 'all', 'saveDataErrorExecution': 'all', 'saveManualExecutions': True}
CABECALHOS = {
    'pessoa_id': ('codigo', 'cod', 'codigoautojur', 'codigodapessoa', 'codpessoa', 'pessoaid', 'id', 'codigopessoa'),
    'cpf': ('cpf', 'cpfcnpj', 'documento'),
    'nome': ('nome', 'nomecompleto', 'cliente', 'pessoa'),
    'data': ('nascimento', 'datadenascimento', 'datanascimento', 'dtnascimento', 'datanasc', 'data'),
}


def chave(t):
    t = unicodedata.normalize('NFKD', str(t or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', t)


def digitos(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r'\D', '', str(v))


def data_iso(v):
    """Aceita célula de data, DD/MM/AAAA, DD-MM-AAAA, DD.MM.AAAA e AAAA-MM-DD. Devolve AAAA-MM-DD ou ''."""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, datetime.date):
        return v.isoformat()
    t = str(v or '').strip()
    m = re.match(r'^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})', t)
    if m:
        d, mes, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', t)
        if not m:
            return ''
        a, mes, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return datetime.date(a, mes, d).isoformat()
    except ValueError:
        return ''


def ler(arquivo):
    if arquivo.lower().endswith(('.xlsx', '.xlsm')):
        import openpyxl
        aba = openpyxl.load_workbook(arquivo, read_only=True, data_only=True).worksheets[0]
        linhas = [list(r) for r in aba.iter_rows(values_only=True)]
    else:
        bruto = open(arquivo, encoding='utf-8-sig', errors='replace').read()
        sep = ';' if bruto.split('\n', 1)[0].count(';') >= bruto.split('\n', 1)[0].count(',') else ','
        linhas = list(csv.reader(bruto.splitlines(), delimiter=sep))
    if not linhas:
        raise SystemExit('Arquivo vazio.')
    cab = [chave(c) for c in linhas[0]]
    col = {campo: next((i for i, c in enumerate(cab) if c in nomes), None) for campo, nomes in CABECALHOS.items()}
    if col['data'] is None or (col['pessoa_id'] is None and col['cpf'] is None):
        raise SystemExit('Cabeçalho não reconhecido. Preciso de "nascimento" e de "codigo" ou "cpf". Achei: ' + ', '.join(cab))

    def cel(r, campo):
        i = col[campo]
        return r[i] if i is not None and i < len(r) and r[i] is not None else ''

    saida, sem_data, data_ruim, sem_chave = [], 0, [], []
    for n, r in enumerate(linhas[1:], start=2):
        if not any(str(c or '').strip() for c in r):
            continue
        cod = digitos(cel(r, 'pessoa_id'))
        cpf = digitos(cel(r, 'cpf'))
        cpf = cpf.zfill(11) if 9 <= len(cpf) <= 11 else cpf
        bruta = cel(r, 'data')
        if str(bruta).strip() == '':
            sem_data += 1          # pessoa sem data na planilha: não vai ao banco
            continue
        d = data_iso(bruta)
        if not d:
            data_ruim.append(n)
            continue
        if not cod and len(cpf) != 11:
            sem_chave.append(n)
            continue
        saida.append({'linha': n, 'pessoa_id': cod, 'cpf': cpf, 'nome': str(cel(r, 'nome')).strip()[:150], 'data': d})
    return saida, {'linhas_com_data': len(saida), 'com_codigo': sum(1 for x in saida if x['pessoa_id']),
                   'so_cpf': sum(1 for x in saida if not x['pessoa_id']), 'pessoas_sem_data_na_planilha': sem_data,
                   'linhas_com_data_invalida': data_ruim, 'linhas_sem_codigo_nem_cpf': sem_chave}


def preparar_runner():
    w = bp.n8n('GET', '/workflows/' + bp.WF)
    sw = next(n for n in w['nodes'] if n['name'] == 'Qual passo?')
    lista = json.loads(re.search(r'(\[.*?\])\.indexOf', sw['parameters']['output']).group(1))
    consulta = open(SQL).read()
    existente = next((n for n in w['nodes'] if n['name'] == NO), None)
    if existente is None:
        y = max(n['position'][1] for n in w['nodes']) + 150
        novo = bp.no(NO, consulta, 560, y)
        w['nodes'].append(novo)
        lista.append(PASSO)
        sw['parameters']['numberOutputs'] = len(lista)
        sw['parameters']['output'] = '={{ ' + json.dumps(lista) + '.indexOf($json.query.passo) }}'
        w['connections']['Qual passo?']['main'].append([{'node': NO, 'type': 'main', 'index': 0}])
        existente = novo
    existente['parameters']['query'] = consulta
    existente['parameters']['options'] = {
        'queryReplacement': "={{ [ JSON.stringify(($json.body || {}).linhas || []), String(($json.body || {}).origem || 'planilha do escritório') ] }}"}
    existente.pop('disabled', None)
    antes = dict(w.get('settings', {}))
    w.setdefault('settings', {}).update(SEM_GUARDAR)
    bp.put(w)
    return antes


def fechar_runner(antes):
    w = bp.n8n('GET', '/workflows/' + bp.WF)
    for n in w['nodes']:
        if n['name'] == NO:
            n['disabled'] = True
    cfg = w.setdefault('settings', {})
    for k in SEM_GUARDAR:
        # A API mantém o valor antigo quando a chave some do pedido; por isso volta ao padrão de forma explícita.
        cfg[k] = antes.get(k, PADRAO_GUARDAR[k])
    bp.put(w)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    linhas, resumo = ler(sys.argv[1])
    print('Arquivo:', json.dumps(resumo, ensure_ascii=False))
    if '--carregar' not in sys.argv:
        print('Só conferência. Para gravar no banco: acrescente --carregar')
        return
    origem = 'planilha do escritório de ' + datetime.date.today().strftime('%d/%m/%Y')
    antes = preparar_runner()
    try:
        bp.n8n('POST', '/workflows/%s/activate' % bp.WF)
        time.sleep(3)
        token = open(bp.SP + '/.atom_banco_token').read().strip()
        req = urllib.request.Request(bp.URL + '?passo=' + PASSO, method='POST',
                                     data=json.dumps({'linhas': linhas, 'origem': origem}).encode(),
                                     headers={'x-atom-token': token, 'content-type': 'application/json'})
        try:
            resp = urllib.request.urlopen(req, timeout=180).read().decode()
        except Exception as e:  # noqa: BLE001
            resp = 'ERRO: ' + str(getattr(e, 'read', lambda: b'')().decode() or e)
    finally:
        bp.n8n('POST', '/workflows/%s/deactivate' % bp.WF)
        fechar_runner(antes)
    open('%s/banco/passo_%s.json' % (bp.SP, PASSO), 'w').write(resp)
    print('Banco:', resp[:3000])


if __name__ == '__main__':
    main()
