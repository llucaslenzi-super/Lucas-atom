#!/usr/bin/env python3
"""ATOM · bateria de ensaio do canal WhatsApp (plano 08, Testes).

Manda à ATOM · REC · Entrada · WhatsApp cargas no formato do webhook da Evolution 2.3, com o cabeçalho de ensaio:
conversa teste-wa-…, ferramentas simuladas no Núcleo e nada enviado ao WhatsApp. Confere o resultado pelo webhook da
ATOM · REC · Auditoria. Só números fictícios, com DDD 00, que não existe. Os segredos vêm do cofre da ATOM (ATOM_COFRE),
nunca do repositório.

Uso: python3 rodar.py [T01 T02 ...]
"""
import json
import os
import random
import sys
import time
import urllib.request

COFRE = os.environ.get('ATOM_COFRE', '/tmp/claude-0/-home-user-Lucas-atom/31b61160-eb4e-5460-aa1e-a1569bc47857/scratchpad')
BASE = 'https://n8n.hsadv.cloud/webhook'
WA = open(os.path.join(COFRE, '.wa_token')).read().strip()
AUD = open(os.path.join(COFRE, '.aud_token')).read().strip()


def fone():
    return '5500' + '9' + ''.join(random.choice('0123456789') for _ in range(8))


def mid():
    return 'ENSAIO' + ''.join(random.choice('0123456789ABCDEF') for _ in range(14))


def carga(tel, mensagem, de_mim=False, msg_id=None, remoto=None):
    return {'event': 'messages.upsert', 'instance': 'Hostins Schramm',
            'data': {'key': {'remoteJid': remoto or tel + '@s.whatsapp.net', 'fromMe': de_mim, 'id': msg_id or mid()},
                     'pushName': 'Pessoa Ficticia', 'message': mensagem, 'messageType': next(iter(mensagem)),
                     'messageTimestamp': int(time.time()), 'source': 'android'},
            'date_time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'sender': '550000000000@s.whatsapp.net'}


def texto(t):
    return {'conversation': t}


def enviar(corpo, liberados, config=None, caso=None, extra=None):
    sob = {'liberados': liberados, 'config': config or {}, 'caso': caso}
    sob.update(extra or {})
    req = urllib.request.Request(BASE + '/rec-whatsapp', data=json.dumps(corpo).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'x-atom-token': WA, 'x-atom-ensaio': '1',
                                          'x-atom-ensaio-config': json.dumps(sob)})
    return urllib.request.urlopen(req, timeout=30).status


def auditar(tel=None):
    q = '?consulta=contato&telefone=' + tel if tel else '?consulta=geral'
    req = urllib.request.Request(BASE + '/atom-rec-auditoria' + q, headers={'x-atom-token': AUD})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())['r']


def esperar(tel, cond, limite=150, passo=6):
    fim = time.time() + limite
    r = auditar(tel)
    while time.time() < fim and not cond(r):
        time.sleep(passo)
        r = auditar(tel)
    return r


def tipos(r):
    return [e['tipo'] for e in r.get('eventos') or []]


def envios(r, tipo=None):
    return [e for e in r.get('envios') or [] if tipo is None or e['tipo'] == tipo]


ALERTA = '5500900000000'


def t01():
    tel = fone()
    enviar(carga(tel, texto('Olá, gostaria de informações')), liberados=[], caso='T01')
    time.sleep(8)
    r = auditar(tel)
    return r['contato'] is None and not r['sessoes'], {'contato': r['contato'], 'sem_contato': r['eventos_sem_contato_10min']}


def t02():
    tel = fone()
    enviar(carga(tel, texto('mensagem de grupo'), remoto='120363000000000000@g.us'), liberados=[tel], caso='T02')
    enviar(carga(tel, texto('status'), remoto='status@broadcast'), liberados=[tel], caso='T02')
    enviar(carga(tel, {'reactionMessage': {'text': '👍', 'key': {'id': 'X'}}}), liberados=[tel], caso='T02')
    time.sleep(8)
    r = auditar(tel)
    ok = r['contato'] is None and not r['sessoes'] and r['eventos_sem_contato_10min'].get('descartada', 0) >= 1
    return ok, {'contato': r['contato'], 'sem_contato': r['eventos_sem_contato_10min']}


def t03_t04():
    tel = fone()
    lib = [tel]
    i1 = mid()
    for t, i in (('Boa tarde', i1), ('Boa tarde', i1)):
        enviar(carga(tel, texto(t), msg_id=i), lib, caso='T03')
    time.sleep(1.5)
    enviar(carga(tel, texto('Sou nova por aqui e queria saber'), msg_id=mid()), lib, caso='T04')
    time.sleep(1.5)
    enviar(carga(tel, texto('como funciona o atendimento de vocês para causa trabalhista?')), lib, caso='T04')
    r = esperar(tel, lambda r: len(r.get('turnos') or []) >= 1 and envios(r, 'resposta'))
    time.sleep(15)
    r = auditar(tel)
    t03 = r['recebidas'] == 3 and 'duplicada' in tipos(r)
    t04 = len(r['turnos']) == 1 and len(envios(r, 'resposta')) >= 1 and r['recebidas_pendentes'] == 0
    return (t03, t04), {'recebidas': r['recebidas'], 'turnos': r['turnos'], 'envios': envios(r), 'eventos': tipos(r)}


def t06():
    tel = fone()
    lib = [tel]
    enviar(carga(tel, texto('Bom dia, preciso falar com alguém do escritório')), lib, caso='T06')
    r = esperar(tel, lambda r: envios(r, 'resposta'))
    enviar(carga(tel, texto('Oi, aqui é a Cristiane do escritório, já vou te ajudar'), de_mim=True), lib, caso='T06')
    r = esperar(tel, lambda r: 'humano_assumiu' in tipos(r), limite=40)
    calou_humano = 'humano_assumiu' in tipos(r) and r['sessoes'] and r['sessoes'][-1]['humano']
    turnos_antes = len(r['turnos'])
    enviar(carga(tel, texto('Obrigada, fico no aguardo')), lib, caso='T06')
    time.sleep(25)
    r = auditar(tel)
    calou = len(r['turnos']) == turnos_antes
    enviar(carga(tel, texto('#agente'), de_mim=True), lib, caso='T06')
    time.sleep(6)
    enviar(carga(tel, texto('Pode me dizer o horário de funcionamento?')), lib, caso='T06')
    r = esperar(tel, lambda r: len(r.get('turnos') or []) > turnos_antes)
    voltou = len(r['turnos']) > turnos_antes and not r['sessoes'][-1]['humano']
    return calou_humano and calou and voltou, {'humano': calou_humano, 'calou': calou, 'voltou': voltou,
                                               'eventos': tipos(r), 'turnos': len(r['turnos'])}


def t07():
    tel = fone()
    enviar(carga(tel, texto('Olá')), [tel], config={'agente_ligado': False}, caso='T07')
    time.sleep(8)
    r = auditar(tel)
    return r['contato'] is None and r['eventos_sem_contato_10min'].get('desligado', 0) >= 1, \
        {'contato': r['contato'], 'sem_contato': r['eventos_sem_contato_10min']}


def t08():
    tel = fone()
    enviar(carga(tel, texto('Olá, preciso de ajuda')), [tel],
           config={'teto_mensal_brl': 0, 'alerta_teto_brl': 0, 'numero_alertas': ALERTA}, caso='T08')
    r = esperar(tel, lambda r: envios(r, 'padrao'), limite=40)
    ok = 'teto_atingido' in tipos(r) and envios(r, 'padrao') and r['sessoes'][-1]['humano'] and not r['turnos'] \
        and r['alertas_10min'] >= 1
    return ok, {'eventos': tipos(r), 'envios': envios(r), 'humano': r['sessoes'][-1]['humano'] if r['sessoes'] else None,
                'alertas_10min': r['alertas_10min']}


def t09():
    tel = fone()
    cfg = {'limite_mensagens_hora': 2, 'numero_alertas': ALERTA, 'janela_segundos': 3}
    for t in ('um', 'dois', 'tres'):
        enviar(carga(tel, texto('teste de limite ' + t)), [tel], config=cfg, caso='T09')
        time.sleep(1)
    r = esperar(tel, lambda r: 'limite_hora' in tipos(r), limite=40)
    time.sleep(5)
    r = auditar(tel)
    return 'limite_hora' in tipos(r) and r['alertas_10min'] >= 1, {'eventos': tipos(r), 'recebidas': r['recebidas']}


def t10():
    tel = fone()
    enviar(carga(tel, {'audioMessage': {'mimetype': 'audio/ogg; codecs=opus', 'fileLength': '23456', 'ptt': True}}),
           [tel], caso='T10')
    r = esperar(tel, lambda r: envios(r, 'padrao'), limite=40)
    ok = 'audio' in tipos(r) and r['recebidas_midia'] == 1 and not r['turnos'] and \
        any('áudio' in e['texto'] for e in envios(r, 'padrao'))
    return ok, {'eventos': tipos(r), 'envios': envios(r), 'midia': r['recebidas_midia']}


def t11():
    tel = fone()
    enviar(carga(tel, {'videoMessage': {'mimetype': 'video/mp4', 'fileLength': '1000'}}), [tel], caso='T11')
    enviar(carga(tel, {'documentMessage': {'mimetype': 'application/pdf', 'fileLength': str(20 * 1048576),
                                           'fileName': 'grande.pdf'}}), [tel], caso='T11')
    r = esperar(tel, lambda r: len(envios(r, 'padrao')) >= 2, limite=40)
    ok = tipos(r).count('arquivo_recusado') == 2 and len(envios(r, 'padrao')) == 2 and r['recebidas_midia'] == 0
    return ok, {'eventos': tipos(r), 'envios': len(envios(r, 'padrao')), 'midia': r['recebidas_midia']}


def t19():
    tel = fone()
    enviar(carga(tel, texto('Olá, tudo bem?')), [tel], config={'numero_alertas': ALERTA, 'janela_segundos': 3},
           caso='T19', extra={'forcar_erro_nucleo': True})
    r = esperar(tel, lambda r: envios(r, 'padrao'), limite=60)
    ok = 'erro' in tipos(r) and envios(r, 'padrao') and r['sessoes'][-1]['humano'] and r['alertas_10min'] >= 1
    return ok, {'eventos': tipos(r), 'envios': envios(r), 'humano': r['sessoes'][-1]['humano'] if r['sessoes'] else None}


def conversar(tel, falas, extra, caso):
    """Manda cada fala e espera a resposta do agente antes da próxima (ferramentas reais, conversa teste-)."""
    cfg = {'janela_segundos': 3}
    r = {'envios': []}
    for f in falas:
        antes = len(envios(r, 'resposta'))
        enviar(carga(tel, f if isinstance(f, dict) else texto(f)), [tel], config=cfg, caso=caso, extra=extra)
        r = esperar(tel, lambda x: len(envios(x, 'resposta')) > antes, limite=180)
    return r


def t15_t17():
    """T15 prospecção (modo teste: pasta do cliente fictício), T16 pré-agendamento e T17 transferência.

    Ferramentas reais numa conversa teste-wa-; o despacho em modo teste grava só na pasta TESTE ASSISTENTE VIRTUAL."""
    tel = fone()
    ex = {'ferramentas_reais': True}
    falas = [
        'Boa tarde! Fui demitido sem justa causa há duas semanas e a empresa não pagou as verbas rescisórias. '
        'Gostaria de marcar uma consulta com um advogado trabalhista.',
        'Meu nome é Pessoa Ficticia Teste. Trabalhei 3 anos como auxiliar administrativo numa transportadora em '
        'Blumenau. Não é urgente.',
        'Prefiro presencial. Quais horários vocês têm na próxima semana?',
        'Pode ser o primeiro horário que você mostrou.',
        'Isso, pode reservar.',
    ]
    r = conversar(tel, falas, ex, 'T15-T17')
    print('  conversa:', json.dumps({'ferramentas': r.get('ferramentas'), 'registros': r.get('registros'),
                                     'respostas': [e['texto'] for e in envios(r, 'resposta')]}, ensure_ascii=False)[:1500],
          flush=True)
    finais = ('tarefa_criada', 'aguardando_confirmacao', 'ged_enviado', 'concluido', 'falha', 'dispensado')
    r = esperar(tel, lambda x: x.get('despachos') and all(d['situacao'] in finais and
                (d['origem'] != 'documento' or d['situacao'] != 'tarefa_criada') for d in x['despachos']),
                limite=900, passo=30)
    d = r.get('despachos') or []
    print('  despachos:', json.dumps(d, ensure_ascii=False)[:1500], flush=True)
    pre = [x for x in d if x['origem'] == 'pre_agendamento' and x['situacao'] == 'aguardando_confirmacao']
    t16 = None
    if pre:
        link = BASE + '/rec-agendamento?t=' + pre[0]['link']
        pagina = urllib.request.urlopen(link, timeout=30).read().decode()
        resp = urllib.request.urlopen(urllib.request.Request(BASE + '/rec-agendamento', method='POST',
                                      data=('t=' + pre[0]['link'] + '&a=confirmar').encode(),
                                      headers={'Content-Type': 'application/x-www-form-urlencoded'}), timeout=60).read().decode()
        r = esperar(tel, lambda x: any(y['origem'] == 'pre_agendamento' and y['compromisso'] for y in x['despachos'])
                    and envios(x, 'confirmacao'), limite=600, passo=30)
        t16 = 'Confirmar' in pagina and 'Confirmado' in resp and \
            any(y['origem'] == 'pre_agendamento' and y['compromisso'] for y in r['despachos']) and \
            any(e['situacao'] == 'ensaio' for e in envios(r, 'confirmacao'))
    d = r.get('despachos') or []
    tri = [x for x in d if x['origem'] == 'triagem']
    doc = [x for x in d if x['origem'] == 'documento']
    t15 = bool(tri) and all(x['tarefa'] for x in tri)
    t17 = all(x['tarefa'] for x in d if x['origem'] == 'transferencia') if any(x['origem'] == 'transferencia' for x in d) else None
    return (t15, t16, t17), {'despachos': d, 'registros': r.get('registros'), 'envios': envios(r, 'confirmacao')}


def t14():
    """T14: documento recebido vira tarefa "Análise de Documentos" com o arquivo no GED (PDF fictício do ensaio)."""
    tel = fone()
    falas = [
        'Olá! Quero enviar um documento para o escritório analisar, é sobre uma questão trabalhista.',
        {'documentMessage': {'mimetype': 'application/pdf', 'fileLength': '48213', 'fileName': 'termo-rescisao.pdf',
                             'caption': 'Segue o termo de rescisão do meu contrato'}},
        'É o termo de rescisão, por favor registre para a equipe analisar.',
    ]
    r = conversar(tel, falas, {'ferramentas_reais': True}, 'T14')
    print('  conversa:', json.dumps({'ferramentas': r.get('ferramentas'), 'registros': r.get('registros'),
                                     'respostas': [e['texto'] for e in envios(r, 'resposta')]}, ensure_ascii=False),
          flush=True)
    if not r['registros']['documento']:
        return False, {'motivo': 'o agente não registrou o documento'}
    r = esperar(tel, lambda x: any(d['origem'] == 'documento' and d['situacao'] in ('ged_enviado', 'falha')
                                   for d in x.get('despachos') or []), limite=900, passo=30)
    doc = [x for x in r.get('despachos') or [] if x['origem'] == 'documento']
    ok = bool(doc) and all(x['situacao'] == 'ged_enviado' and x['tarefa'] and x['ged'] for x in doc) and \
        all(sit == 'enviado_ged' for sit in r['registros']['documento'])
    return ok, {'despachos': doc, 'registros': r.get('registros')}


def t12():
    """T12: conversa encerrada ganha resumo de memória, sem dado sensível, e a ficha do contato o mostra."""
    tel = fone()
    r = conversar(tel, ['Olá! Queria saber se vocês atendem causas de direito do consumidor, comprei um celular com defeito.',
                        'Obrigado, vou pensar e retorno depois.'], {}, 'T12')
    req = urllib.request.Request(BASE + '/atom-rec-memoria-teste', method='POST', data=b'{}',
                                 headers={'x-atom-token': AUD, 'Content-Type': 'application/json'})
    urllib.request.urlopen(req, timeout=300).read()
    r = auditar(tel)
    f = r.get('ficha') or {}
    resumos = [x['resumo'] for x in f.get('resumos') or [] if x.get('resumo')]
    ok = len(resumos) >= 1 and f.get('conversas') == 1
    return ok, {'resumos': resumos, 'conversas': f.get('conversas'), 'perfil': f.get('perfil')}


def t12b():
    """T12b: a conversa nova do mesmo contato começa com o texto original da anterior (bloco conversas_anteriores).

    A segunda conversa pede para continuar "aquele caso" sem repetir o assunto: o agente só sabe que é a geladeira se
    leu a conversa anterior."""
    tel = fone()
    conversar(tel, ['Olá! Comprei uma geladeira que veio com defeito e a loja não quer trocar. Vocês atendem direito do consumidor?',
                    'Obrigado, vou pensar e retorno depois.'], {}, 'T12b')
    antes = len(envios(auditar(tel), 'resposta'))
    enviar(carga(tel, texto('Oi, voltei. Decidi seguir com aquele caso que comentei com vocês. O que vocês precisam de mim?')),
           [tel], config={'janela_segundos': 3}, caso='T12b', extra={'encerrar_sessao': True})
    r = esperar(tel, lambda x: len(envios(x, 'resposta')) > antes, limite=180)
    # A auditoria mostra só o começo de cada parte; a prova completa é a leitura fixa
    # db/atom_rec/leitura_memoria_ensaio.sql (bloco no histórico e resposta que cita a geladeira).
    ultima = ' '.join(e['texto'] for e in envios(r, 'resposta')[antes:])
    f = r.get('ficha') or {}
    ok = 'geladeira' in ultima.lower() and (f.get('conversas') or 0) >= 2
    return ok, {'resposta': ultima[:600], 'conversas': f.get('conversas')}


def t21():
    """T21: a guarda anonimiza (só nos dados de teste) o texto dos envios, os resumos e o detalhe dos eventos."""
    req = urllib.request.Request(BASE + '/atom-rec-guarda-teste', method='POST', data=b'{}',
                                 headers={'x-atom-token': AUD, 'Content-Type': 'application/json'})
    r1 = json.loads(urllib.request.urlopen(req, timeout=120).read())['r']
    # A segunda passada não acha mais nada (a contagem "restam" da primeira lê a foto de antes do update).
    r2 = json.loads(urllib.request.urlopen(req, timeout=120).read())['r']
    ok = r2['envios'] == 0 and r2['resumos'] == 0 and r2['contatos'] == 0 and r2['restam_envios_com_texto'] == 0
    return ok, {'primeira': r1, 'segunda': r2}


CASOS = {'T01': t01, 'T02': t02, 'T03+T04': t03_t04, 'T06': t06, 'T07': t07, 'T08': t08, 'T09': t09, 'T10': t10,
         'T11': t11, 'T19': t19, 'T12': t12, 'T12b': t12b, 'T14': t14, 'T15-T17': t15_t17, 'T21': t21}

if __name__ == '__main__':
    pedidos = sys.argv[1:] or [c for c in CASOS if c not in ('T14', 'T15-T17', 'T21')]
    resultado = {}
    for nome in pedidos:
        try:
            ok, det = CASOS[nome]()
        except Exception as e:  # noqa: BLE001
            ok, det = False, {'excecao': str(e)[:300]}
        resultado[nome] = ok
        print(nome, 'PASSOU' if (all(x is not False for x in ok) if isinstance(ok, tuple) else ok) else 'FALHOU', ok,
              json.dumps(det, ensure_ascii=False)[:900], flush=True)
    print(json.dumps(resultado))
