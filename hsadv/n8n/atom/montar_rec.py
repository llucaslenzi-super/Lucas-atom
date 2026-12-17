#!/usr/bin/env python3
"""ATOM · montador dos workflows ATOM · REC · na VPS (n8n.hsadv.cloud).

Gera o JSON de cada workflow e cria ou atualiza pela API pública do n8n. Nenhum segredo aqui: as chaves ficam no
cofre da ATOM (arquivo fora do repositório, em ATOM_COFRE) e nas credenciais do n8n, citadas só pelo id.

Uso: python3 montar_rec.py [nome-curto ...]   (sem argumento: todos, na ordem de dependência)
"""
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
COFRE = os.environ.get('ATOM_COFRE', '/tmp/claude-0/-home-user-Lucas-atom/31b61160-eb4e-5460-aa1e-a1569bc47857/scratchpad')
IDS = os.path.join(AQUI, 'ids.json')

EVOLUTION = 'http://34.39.208.18'
NUCLEO = '6h8pcaxmlHh3wt48'
ESPECIFICACAO = 'Sn4rUKmDCX5kbxRC'
CRED_PG = {'postgres': {'id': 'LndNofFMfXGWchc1', 'name': 'Postgres - Agente de Recepção'}}
CRED_EVO = {'httpHeaderAuth': {'id': 'crFgdsmhFOYX1gUY', 'name': 'Evolution API - HSADV'}}
CRED_WA = {'httpHeaderAuth': {'id': 'yalpv6keybVAih0m', 'name': 'ATOM · REC · WhatsApp · Token'}}
CRED_AUD = {'httpHeaderAuth': {'id': '2knghIZx2ZQ5RkQt', 'name': 'ATOM · REC · Auditoria · Token'}}


def carregar_ids():
    return json.load(open(IDS)) if os.path.exists(IDS) else {}


class WF:
    def __init__(self, nome, nota):
        self.nome, self.nos, self.lig, self.x = nome, [], {}, 0
        self.no('Nota', 'n8n-nodes-base.stickyNote', 1, {'content': nota, 'height': 260, 'width': 520, 'color': 5},
                pos=[-40, -360])

    def no(self, nome, tipo, versao, params, cred=None, pos=None, **extra):
        if pos is None:
            self.x += 240
            pos = [self.x, extra.pop('y', 0)]
        else:
            extra.pop('y', None)
        n = {'parameters': params, 'name': nome, 'type': tipo, 'typeVersion': versao, 'position': pos}
        if cred:
            n['credentials'] = cred
        n.update(extra)
        self.nos.append(n)
        return nome

    def liga(self, a, b, saida=0):
        m = self.lig.setdefault(a, {'main': []})['main']
        while len(m) <= saida:
            m.append([])
        m[saida].append({'node': b, 'type': 'main', 'index': 0})

    def cadeia(self, *nomes):
        for a, b in zip(nomes, nomes[1:]):
            self.liga(a, b)

    def json(self, settings):
        return {'name': self.nome, 'nodes': self.nos, 'connections': self.lig, 'settings': settings}


def code(js):
    return {'mode': 'runOnceForAllItems', 'language': 'javaScript', 'jsCode': js.strip() + '\n'}


def sql(q, params=None, once=True):
    p = {'operation': 'executeQuery', 'query': q.strip(), 'options': {'connectionTimeout': 20}}
    if params:
        p['options']['queryReplacement'] = '={{ ' + params + ' }}'
    return p


def se(expr):
    return {'conditions': {'options': {'caseSensitive': True, 'leftValue': '', 'typeValidation': 'loose', 'version': 2},
                           'conditions': [{'id': 'c1', 'leftValue': '={{ ' + expr + ' }}', 'rightValue': '',
                                           'operator': {'type': 'boolean', 'operation': 'true', 'singleValue': True}}],
                           'combinator': 'and'}, 'options': {}}


def chamar(wid, esperar=True):
    return {'source': 'database', 'workflowId': {'__rl': True, 'mode': 'id', 'value': wid}, 'mode': 'once',
            'options': {'waitForSubWorkflow': esperar}}


def rotas(expr, nomes):
    """Switch em modo expressão: a saída é o índice de expr em nomes. Valor fora da lista (por exemplo 'parar') vai para
    uma saída a mais, sem ligação, e a execução termina ali sem erro."""
    n = len(nomes)
    return {'mode': 'expression', 'numberOutputs': n + 1,
            'output': '={{ ((i) => (i < 0 ? ' + str(n) + ' : i))(' + json.dumps(nomes) + '.indexOf(' + expr + ')) }}'}


def ajustes(ids, timeout=120, vigia=True):
    s = {'executionOrder': 'v1', 'timezone': 'America/Sao_Paulo', 'executionTimeout': timeout,
         'callerPolicy': 'workflowsFromSameOwner', 'saveDataErrorExecution': 'all',
         'saveDataSuccessExecution': 'none', 'saveManualExecutions': False}
    if vigia and ids.get('vigia'):
        s['errorWorkflow'] = ids['vigia']
    return s


# --------------------------------------------------------------------------------------------------------------------
# Vigia: errorWorkflow de todos os ATOM · REC ·. Registra o erro e alerta o número interno, no máximo 5 vezes em 10 min.
# --------------------------------------------------------------------------------------------------------------------
def vigia(ids):
    w = WF('ATOM · REC · Vigia', '## ATOM · REC · Vigia\n\nRecebe o erro de qualquer workflow ATOM · REC ·, grava em '
           'atom_rec.evento (só nome do workflow, nó, execução e começo da mensagem) e alerta o número interno de '
           'atom_rec.config.numero_alertas, no máximo 5 vezes em 10 minutos. Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('Erro', 'n8n-nodes-base.errorTrigger', 1, {})
    w.no('Registrar o erro', 'n8n-nodes-base.postgres', 2.6, sql("""
with e as (
  insert into atom_rec.evento (tipo, detalhe)
  values ('erro', jsonb_build_object('workflow', $1, 'no', $2, 'execucao', $3, 'mensagem', left($4, 120)))
  returning 1
)
select (select valor #>> '{}' from atom_rec.config where chave = 'numero_alertas') as numero,
       (select valor #>> '{}' from atom_rec.config where chave = 'instancia_evolution') as instancia,
       (select count(*) from atom_rec.evento where tipo = 'erro' and criado_em > now() - interval '10 minutes') as recentes,
       (select count(*) from e) as gravado;""",
        "[ String(($json.workflow || {}).name || ''), String(($json.execution || {}).lastNodeExecuted || ''), "
        "String(($json.execution || {}).id || ''), String((($json.execution || {}).error || {}).message || '') ]"),
        cred=CRED_PG)
    w.no('Alertar?', 'n8n-nodes-base.if', 2.2, se("!!$json.numero && Number($json.recentes) <= 5"))
    w.no('Alertar', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'POST',
        'url': '={{ "' + EVOLUTION + '/message/sendText/" + encodeURIComponent($json.instancia || "Hostins Schramm") }}',
        'authentication': 'genericCredentialType', 'genericAuthType': 'httpHeaderAuth',
        'sendBody': True, 'specifyBody': 'json',
        'jsonBody': "={{ JSON.stringify({ number: $json.numero, text: 'ATOM · Recepção: erro no workflow ' + "
                    "$('Erro').first().json.workflow.name + ', nó ' + ($('Erro').first().json.execution.lastNodeExecuted || '?') + "
                    "', execução ' + ($('Erro').first().json.execution.id || '?') + '. Conversas afetadas ficam com a equipe.' }) }}",
        'options': {'timeout': 20000}}, cred=CRED_EVO, onError='continueRegularOutput')
    w.cadeia('Erro', 'Registrar o erro', 'Alertar?', 'Alertar')
    return w.json(ajustes(ids, 60, vigia=False))


# --------------------------------------------------------------------------------------------------------------------
# Envio: subworkflow. Recebe {mensagens:[{telefone,texto,tipo,contato_externo,sessao_id,turno_id}], ensaio, instancia,
# partes_maximas}. Quebra a resposta em até N partes, manda pela Evolution com "digitando…" (delay) e grava cada envio.
# Em ensaio não chama a Evolution e grava situacao = ensaio.
# --------------------------------------------------------------------------------------------------------------------
def envio(ids):
    w = WF('ATOM · REC · Envio · WhatsApp', '## ATOM · REC · Envio · WhatsApp\n\nSubworkflow. Quebra a resposta em '
           'até partes_maximas mensagens, manda pela Evolution (sendText com delay, que mostra "digitando…"), uma por vez, '
           'com 3 tentativas, e grava cada id em atom_rec.envio. Em ensaio não chama a Evolution. Se tudo falhar, '
           'para com erro e o Vigia alerta. Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('Entrada', 'n8n-nodes-base.executeWorkflowTrigger', 1.1, {'inputSource': 'passthrough'})
    w.no('Partes', 'n8n-nodes-base.code', 2, code(r"""
// ATOM · Envio · Partes: uma mensagem por parte, na ordem. Resposta do agente quebra por parágrafo; o excedente vai
// junto na última parte. Mensagens fixas e alertas vão inteiros.
const e = $input.first().json;
const base = '""" + EVOLUTION + r"""';
const inst = String(e.instancia || 'Hostins Schramm');
const max = Math.max(1, Number(e.partes_maximas) || 3);
const itens = [];
for (const m of (Array.isArray(e.mensagens) ? e.mensagens : [])) {
  const texto = String(m.texto || '').trim();
  const tel = String(m.telefone || '').replace(/\D/g, '');
  if (!texto || !/^[0-9]{10,15}$/.test(tel)) continue;
  let partes = m.tipo === 'resposta' ? texto.split(/\n\s*\n/).map((x) => x.trim()).filter(Boolean) : [texto];
  if (partes.length > max) partes = [...partes.slice(0, max - 1), partes.slice(max - 1).join('\n\n')];
  partes.forEach((p, i) => itens.push({ json: {
    url: base + '/message/sendText/' + encodeURIComponent(inst),
    corpo: { number: tel, text: p, delay: Math.min(6000, Math.max(1200, p.length * 35)), linkPreview: false },
    ensaio: e.ensaio === true,
    contato_externo: String(m.contato_externo || 'interno'),
    sessao_id: m.sessao_id || null,
    turno_id: m.turno_id || null,
    tipo: m.tipo || 'resposta',
    parte: i + 1,
    conteudo: p,
  } }));
}
return itens;"""))
    w.no('Ensaio?', 'n8n-nodes-base.if', 2.2, se('$json.ensaio === true'))
    w.no('Simular o envio', 'n8n-nodes-base.code', 2, code(r"""
return $input.all().map((it, i) => ({ json: { ...it.json, mensagem_evolution: 'ensaio-' + $execution.id + '-' + (i + 1), situacao: 'ensaio', erro: null } }));"""),
         y=-160)
    w.x -= 240
    w.no('Enviar', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'POST', 'url': '={{ $json.url }}',
        'authentication': 'genericCredentialType', 'genericAuthType': 'httpHeaderAuth',
        'sendBody': True, 'specifyBody': 'json', 'jsonBody': '={{ JSON.stringify($json.corpo) }}',
        'options': {'timeout': 30000, 'batching': {'batch': {'batchSize': 1, 'batchInterval': 400}}}},
        cred=CRED_EVO, y=160, retryOnFail=True, maxTries=3, waitBetweenTries=3000, onError='continueRegularOutput')
    w.no('Resultado', 'n8n-nodes-base.code', 2, code(r"""
const partes = $('Partes').all();
return $input.all().map((it, i) => {
  const o = partes[i] ? partes[i].json : {};
  const r = it.json || {};
  const id = r.key && r.key.id ? String(r.key.id) : null;
  const erro = id ? null : String((r.error && (r.error.message || r.error)) || 'sem identificador na resposta').slice(0, 200);
  return { json: { ...o, mensagem_evolution: id, situacao: id ? 'enviado' : 'falha', erro } };
});"""), y=160)
    w.no('Gravar os envios', 'n8n-nodes-base.postgres', 2.6, sql("""
with g as (
  insert into atom_rec.envio (mensagem_evolution, sessao_id, turno_id, contato_externo, tipo, parte, conteudo, situacao, erro)
  select x.mensagem_evolution, x.sessao_id, x.turno_id, x.contato_externo, x.tipo, x.parte, x.conteudo, x.situacao, x.erro
    from jsonb_to_recordset($1::jsonb) as x(mensagem_evolution text, sessao_id bigint, turno_id bigint, contato_externo text,
                                             tipo text, parte smallint, conteudo text, situacao text, erro text)
  on conflict (mensagem_evolution) do nothing
  returning situacao
)
select count(*) filter (where situacao <> 'falha') as ok, count(*) filter (where situacao = 'falha') as falhas from g;""",
        "[ JSON.stringify($input.all().map((i) => ({ mensagem_evolution: i.json.mensagem_evolution, sessao_id: i.json.sessao_id, "
        "turno_id: i.json.turno_id, contato_externo: i.json.contato_externo, tipo: i.json.tipo, parte: i.json.parte, "
        "conteudo: i.json.conteudo, situacao: i.json.situacao, erro: i.json.erro }))) ]"),
        cred=CRED_PG, executeOnce=True)
    w.no('Tudo falhou?', 'n8n-nodes-base.if', 2.2, se('Number($json.ok) === 0 && Number($json.falhas) > 0'))
    w.no('Parar com erro', 'n8n-nodes-base.stopAndError', 1,
         {'errorMessage': '={{ "Envio pela Evolution falhou em todas as partes (" + $json.falhas + ")." }}'}, y=-160)
    w.x -= 240
    w.no('Resumo', 'n8n-nodes-base.code', 2, code(r"""
const g = $('Gravar os envios').first().json;
return [{ json: { enviados: Number(g.ok), falhas: Number(g.falhas) } }];"""), y=160)
    w.cadeia('Entrada', 'Partes', 'Ensaio?')
    w.liga('Ensaio?', 'Simular o envio', 0)
    w.liga('Ensaio?', 'Enviar', 1)
    w.cadeia('Enviar', 'Resultado', 'Gravar os envios')
    w.liga('Simular o envio', 'Gravar os envios')
    w.liga('Gravar os envios', 'Tudo falhou?')
    w.liga('Tudo falhou?', 'Parar com erro', 0)
    w.liga('Tudo falhou?', 'Resumo', 1)
    return w.json(ajustes(ids, 120))


# --------------------------------------------------------------------------------------------------------------------
# Entrada: webhook da Evolution.
# --------------------------------------------------------------------------------------------------------------------
LER = r"""
// ATOM · Entrada · Ler o evento (plano 08, E2). Lê o webhook da Evolution 2.3 (messages.upsert, presence.update,
// connection.update). Ensaio: cabeçalho x-atom-ensaio = 1, com sobreposições em x-atom-ensaio-config (JSON:
// liberados, config, caso); só vale com o segredo do webhook, que o n8n já conferiu.
const it = $input.first().json;
const h = it.headers || {};
const b = it.body || {};
const ensaio = String(h['x-atom-ensaio'] || '') === '1';
let sobrepor = {};
if (ensaio) { try { sobrepor = JSON.parse(String(h['x-atom-ensaio-config'] || '{}')) || {}; } catch (e) { sobrepor = {}; } }
const evento = String(b.event || '').toLowerCase().replace(/_/g, '.');
const d = b.data || {};
const base = { ensaio, sobrepor, evento, recebido_em: Date.now() };
const pn = (j) => (typeof j === 'string' && /@s\.whatsapp\.net$/.test(j) ? j.split('@')[0].split(':')[0] : '');
const num = (v) => (v && typeof v === 'object' ? Number(v.low || 0) + Number(v.high || 0) * 4294967296 : Number(v || 0));
if (evento === 'presence.update') {
  const pres = d.presences || {};
  const estados = Object.values(pres).map((p) => p && p.lastKnownPresence);
  const tel = pn(String(d.id || '')) || pn(Object.keys(pres)[0]);
  return [{ json: { ...base, previa: 'presenca', telefone: tel, lid: null, digitando: estados.includes('composing') || estados.includes('recording') } }];
}
if (evento === 'connection.update') return [{ json: { ...base, previa: 'conexao', estado: String(d.state || ''), telefone: '', lid: null } }];
if (evento !== 'messages.upsert') return [{ json: { ...base, previa: 'ignorar', motivo: 'outro_evento', telefone: '', lid: null } }];
const k = d.key || {};
const m = d.message || {};
const remoto = String(k.remoteJid || '');
let descarte = null;
if (/@g\.us$/.test(remoto)) descarte = 'grupo';
else if (/@broadcast$/.test(remoto)) descarte = 'status';
else if (/@newsletter$/.test(remoto)) descarte = 'canal';
const lid = /@lid$/.test(remoto) ? remoto : (/@lid$/.test(String(k.remoteJidAlt || '')) ? String(k.remoteJidAlt) : null);
const telefone = pn(remoto) || pn(k.remoteJidAlt) || pn(k.senderPn) || pn(d.remoteJidAlt) || '';
let tipo = 'outro', texto = '', mime = '', tamanho = 0, nome_arquivo = '';
const doc = m.documentMessage || ((m.documentWithCaptionMessage || {}).message || {}).documentMessage;
if (m.conversation) { tipo = 'texto'; texto = m.conversation; }
else if (m.extendedTextMessage) { tipo = 'texto'; texto = m.extendedTextMessage.text || ''; }
else if (m.imageMessage) { tipo = 'imagem'; texto = m.imageMessage.caption || ''; mime = m.imageMessage.mimetype || 'image/jpeg'; tamanho = num(m.imageMessage.fileLength); }
else if (doc) { tipo = 'documento'; texto = doc.caption || ''; mime = doc.mimetype || ''; tamanho = num(doc.fileLength); nome_arquivo = String(doc.fileName || ''); }
else if (m.audioMessage) { tipo = 'audio'; mime = m.audioMessage.mimetype || 'audio/ogg'; tamanho = num(m.audioMessage.fileLength); }
else if (m.videoMessage) { tipo = 'video'; texto = m.videoMessage.caption || ''; mime = m.videoMessage.mimetype || 'video/mp4'; tamanho = num(m.videoMessage.fileLength); }
else if (m.stickerMessage) descarte = descarte || 'figurinha';
else if (m.reactionMessage) descarte = descarte || 'reacao';
else if (m.locationMessage || m.liveLocationMessage) descarte = descarte || 'localizacao';
else if (m.contactMessage || m.contactsArrayMessage) descarte = descarte || 'contato';
else if (m.protocolMessage) descarte = descarte || 'apagada_ou_protocolo';
else if (m.editedMessage) descarte = descarte || 'editada';
else descarte = descarte || 'tipo_desconhecido';
texto = String(texto || '').trim();
const fromMe = k.fromMe === true;
const cmd = fromMe ? texto.match(/^#(pausar|agente)\b/i) : null;
return [{ json: { ...base, previa: descarte ? 'descartar' : 'mensagem', motivo: descarte, id: String(k.id || ''), from_me: fromMe,
  telefone, jid: telefone ? telefone + '@s.whatsapp.net' : null, lid, nome: String(d.pushName || '').slice(0, 80),
  tipo, texto, mime, tamanho, nome_arquivo, comando: cmd ? cmd[1].toLowerCase() : null } }];
"""

DECIDIR = r"""
// ATOM · Entrada · Decidir: interruptor, lista de números liberados e tipo de evento. Nada é gravado sobre número fora
// da lista além de um evento sem identificação.
const r = $('Ler o evento').first().json;
const s = $json;
const cfg = { ...(s.cfg || {}), ...(r.ensaio ? (r.sobrepor.config || {}) : {}) };
const tel = String(s.telefone || '');
const lista = r.ensaio && Array.isArray(r.sobrepor.liberados) ? r.sobrepor.liberados.map(String) : null;
const liberado = !!tel && (cfg.somente_liberados === false || (lista ? lista.includes(tel) : s.liberado_lista === true));
let rota = 'parar', evento = null;
if (r.previa === 'conexao') { rota = 'evento'; evento = { tipo: 'conexao', detalhe: { estado: r.estado, origem: 'webhook' } }; }
else if (!liberado) { if (r.previa === 'mensagem' && !r.from_me) { rota = 'evento'; evento = { tipo: 'fora_da_lista', detalhe: {} }; } }
else if (r.previa === 'presenca') rota = 'presenca';
else if (r.previa === 'descartar') { rota = 'evento'; evento = { tipo: 'descartada', detalhe: { motivo: r.motivo } }; }
else if (r.from_me) rota = r.comando ? 'comando' : 'humano';
else if (cfg.agente_ligado === false) { rota = 'evento'; evento = { tipo: 'desligado', detalhe: {} }; }
else rota = 'mensagem';
if (evento && r.ensaio) evento.detalhe.ensaio = true;
return [{ json: { rota, evento, telefone: tel, cfg, ensaio: r.ensaio,
  numero_alertas: cfg.numero_alertas ? String(cfg.numero_alertas) : null,
  instancia: String(cfg.instancia_evolution || 'Hostins Schramm'), partes_maximas: Number(cfg.partes_maximas) || 3 } }];
"""

CLASSIFICAR = r"""
// ATOM · Entrada · Classificar (plano 08, E2, E5): duplicada, limite por hora, arquivo e áudio, teto de gasto.
const r = $('Ler o evento').first().json;
const d = $('Decidir').first().json;
const c = $json;
const cfg = d.cfg;
const tel = d.telefone;
const contato = c.contato_externo;
const eventos = [];
const envios = [];
const alertar = (t) => { if (d.numero_alertas) envios.push({ telefone: d.numero_alertas, texto: 'ATOM · Recepção: ' + t, tipo: 'alerta', contato_externo: 'interno' }); };
const responder = (t) => envios.push({ telefone: tel, texto: t, tipo: 'padrao', contato_externo: contato });
const FRASE_AUDIO = 'Não consigo ouvir áudios por aqui. Pode me escrever, por favor?';
const FRASE_ARQUIVO = 'Esse tipo de arquivo eu não consigo receber por aqui. Se puder, envie em PDF, imagem, Word ou Excel, com até ' + cfg.tamanho_maximo_mb + ' MB.';
const FRASE_TETO = 'Recebemos a sua mensagem. Um atendente da nossa equipe vai continuar o seu atendimento por aqui. Permanecemos à disposição.';
let gravar = false, origem = 'texto', conteudo = r.texto, midia = null, marcar_humano = false, seguir = false;
const teto = Number(cfg.teto_mensal_brl), alerta = Number(cfg.alerta_teto_brl), gasto = Number(c.gasto_mes_brl);
const limite = Number(cfg.limite_mensagens_hora) || 20;
const tamanhoMax = Number(cfg.tamanho_maximo_mb || 16) * 1048576;
const aceitos = Array.isArray(cfg.tipos_aceitos) ? cfg.tipos_aceitos : [];
if (c.duplicada) {
  eventos.push({ tipo: 'duplicada', detalhe: {} });
} else if (Number(c.recebidas_hora) >= limite) {
  gravar = true;
  eventos.push({ tipo: 'limite_hora', detalhe: { recebidas_hora: Number(c.recebidas_hora), limite } });
  if (!c.limite_alertado) alertar('um contato passou de ' + limite + ' mensagens em 1 hora. O agente parou de responder a ele por enquanto.');
} else {
  if (['imagem', 'documento', 'video', 'audio'].includes(r.tipo)) {
    const okTipo = aceitos.some((p) => String(r.mime || '').startsWith(p));
    const okTamanho = !r.tamanho || r.tamanho <= tamanhoMax;
    if (!okTipo || !okTamanho) {
      eventos.push({ tipo: 'arquivo_recusado', detalhe: { tipo: r.tipo, mime: r.mime, mb: Math.round((r.tamanho / 1048576) * 10) / 10 } });
      responder(FRASE_ARQUIVO);
      if (r.texto) { gravar = true; seguir = true; }
    } else if (r.tipo === 'audio') {
      eventos.push({ tipo: 'audio', detalhe: {} });
      gravar = true; origem = 'midia'; conteudo = null; midia = 'wa:' + r.id;
      responder(FRASE_AUDIO);
    } else {
      // Até o Núcleo preencher midias_recebidas (pedido ao Dr. Fábio, plano 08, E9), o identificador vai no texto.
      gravar = true; seguir = true; midia = 'wa:' + r.id; origem = r.texto ? 'legenda_midia' : 'midia';
      const desc = r.tipo === 'imagem' ? 'imagem' : r.tipo === 'video' ? 'vídeo' : 'documento' + (r.nome_arquivo ? ' "' + r.nome_arquivo.slice(0, 60) + '"' : '');
      conteudo = (r.texto ? r.texto + '\n' : '') + '[arquivo recebido: ' + desc + '; identificador ' + midia + ']';
    }
  } else {
    gravar = true; seguir = !!r.texto;
  }
  if (seguir && gasto >= teto) {
    seguir = false;
    eventos.push({ tipo: 'teto_atingido', detalhe: { gasto_mes_brl: gasto, teto } });
    if (c.com_humano !== true) {
      marcar_humano = true;
      responder(FRASE_TETO);
      alertar('o gasto do mês com o modelo chegou ao teto de R$ ' + teto + '. O agente parou e as conversas novas ficam com a equipe.');
    }
  } else if (gasto >= alerta && !c.teto_alertado) {
    eventos.push({ tipo: 'teto_alerta', detalhe: { gasto_mes_brl: gasto, alerta } });
    alertar('o gasto do mês com o modelo chegou a R$ ' + gasto.toFixed(2) + ', perto do teto de R$ ' + teto + '.');
  }
}
if (r.ensaio) eventos.push({ tipo: 'ensaio', detalhe: { caso: r.sobrepor.caso || null } });
return [{ json: { contato_externo: contato, conversa_externa: c.conversa_externa, telefone: tel,
  mensagem_externa: 'wa-' + r.id, origem, conteudo: conteudo || '', midia_externa: midia || '', gravar, marcar_humano,
  seguir, eventos, envios, ensaio: r.ensaio } }];
"""


def entrada(ids):
    w = WF('ATOM · REC · Entrada · WhatsApp', '## ATOM · REC · Entrada · WhatsApp\n\nWebhook da Evolution (segredo no '
           'cabeçalho x-atom-token). Descarta grupo, status e o que não é mensagem; só atende números liberados; '
           'resposta do celular do escritório passa a conversa à equipe (#pausar / #agente); grava a mensagem com o SQL '
           'do REC · Entrada · Caixa; limite por hora, arquivo, áudio e teto de R$ 50; janela de silêncio com espera '
           'enquanto o cliente digita; chama o REC · Agente · Núcleo e o ATOM · REC · Envio · WhatsApp. Ensaio pelo '
           'cabeçalho x-atom-ensaio: conversa teste-wa-…, ferramentas simuladas e nada enviado. Gerado por '
           'hsadv/n8n/atom/montar_rec.py.')
    w.no('Webhook da Evolution', 'n8n-nodes-base.webhook', 2, {
        'httpMethod': 'POST', 'path': 'rec-whatsapp', 'authentication': 'headerAuth', 'responseMode': 'onReceived',
        'options': {}}, cred=CRED_WA, webhookId='a70b1c2e-5f3d-4e8a-9b61-7a0e6c1d2f4b')
    w.no('Ler o evento', 'n8n-nodes-base.code', 2, code(LER))
    w.no('Relevante?', 'n8n-nodes-base.if', 2.2, se("$json.previa !== 'ignorar' && !['grupo', 'status', 'canal'].includes($json.motivo)"))
    w.no('Estado', 'n8n-nodes-base.postgres', 2.6, sql("""
with t as (
  select coalesce(nullif($1, ''), (select c.telefone from atom_rec.contato c where c.lid = nullif($2, '') limit 1)) as telefone
)
select (select jsonb_object_agg(chave, valor) from atom_rec.config) as cfg, t.telefone,
       exists (select 1 from atom_rec.numero_liberado n where n.telefone = t.telefone and n.ativo) as liberado_lista
  from t;""", "[ $json.telefone || '', $json.lid || '' ]"), cred=CRED_PG)
    w.no('Decidir', 'n8n-nodes-base.code', 2, code(DECIDIR))
    w.no('Rota', 'n8n-nodes-base.switch', 3.2, rotas('$json.rota', ['mensagem', 'humano', 'comando', 'presenca', 'evento']))
    xr = w.x
    # 0 · mensagem
    w.no('Contexto', 'n8n-nodes-base.postgres', 2.6, sql("""
with ct as (select atom_rec.contato_id($1, $2, $3, $4) as contato),
cv as (select (case when $5::boolean then 'teste-' else '' end) || contato as conversa, contato from ct)
select cv.contato as contato_externo, cv.conversa as conversa_externa,
       (select count(*) from recepcao.mensagem m join recepcao.sessao s on s.id = m.sessao_id
         where s.conversa_externa = cv.conversa and m.direcao = 'recebida' and m.criada_em > now() - interval '1 hour') as recebidas_hora,
       (select coalesce(sum(t.custo_estimado_brl), 0) from recepcao.turno t
         where t.iniciado_em >= (date_trunc('month', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo'))
       + (select coalesce(sum(m.custo_estimado_brl), 0) from atom_rec.memoria_sessao m
         where m.gerado_em >= (date_trunc('month', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo')) as gasto_mes_brl,
       exists (select 1 from atom_rec.evento e where e.tipo = 'teto_alerta' and e.criado_em >= date_trunc('month', now())) as teto_alertado,
       exists (select 1 from atom_rec.evento e where e.tipo = 'limite_hora' and e.contato_externo = cv.contato
                  and e.criado_em > now() - interval '1 hour') as limite_alertado,
       exists (select 1 from recepcao.mensagem m where m.mensagem_externa = $6) as duplicada,
       (select s.atribuida_a_humano from recepcao.sessao s where s.conversa_externa = cv.conversa and s.encerrada_em is null) as com_humano
  from cv;""", "[ $json.telefone, $('Ler o evento').first().json.jid || '', $('Ler o evento').first().json.lid || '', "
                 "$('Ler o evento').first().json.nome || '', $json.ensaio === true, 'wa-' + $('Ler o evento').first().json.id ]"),
         cred=CRED_PG, pos=[xr + 240, -400])
    w.no('Classificar', 'n8n-nodes-base.code', 2, code(CLASSIFICAR), pos=[xr + 480, -400])
    w.no('Especificação', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ESPECIFICACAO), pos=[xr + 720, -400])
    w.no('Encerrar sessões inativas', 'n8n-nodes-base.postgres', 2.6, sql("""
with encerradas as (
  update recepcao.sessao set encerrada_em = now(), atualizada_em = now()
   where $3::boolean and conversa_externa = $1 and encerrada_em is null
     and coalesce(ultima_mensagem_em, criada_em) < now() - make_interval(hours => $2::int)
  returning 1
)
select count(*) as encerradas from encerradas;""",
        "[ $('Classificar').first().json.conversa_externa, "
        # Ensaio do T12b: encerra antes a conversa teste- aberta, para a próxima fala abrir uma sessão nova.
        "($('Classificar').first().json.ensaio === true && ($('Ler o evento').first().json.sobrepor || {}).encerrar_sessao === true) "
        "? 0 : (Number($json.parametros.inatividade_horas) || 8), $('Classificar').first().json.gravar ]"),
         cred=CRED_PG, pos=[xr + 960, -400])
    w.no('Gravar a mensagem', 'n8n-nodes-base.postgres', 2.6, sql("""
with s as (
  insert into recepcao.sessao (conversa_externa, contato_externo, ultima_mensagem_em, atribuida_a_humano)
  select $1, $2, now(), $7::boolean where $8::boolean
  on conflict (conversa_externa) where encerrada_em is null
  do update set ultima_mensagem_em = now(), atualizada_em = now(),
     atribuida_a_humano = recepcao.sessao.atribuida_a_humano or excluded.atribuida_a_humano
  returning id
), m as (
  insert into recepcao.mensagem (sessao_id, mensagem_externa, direcao, origem, conteudo, midia_externa)
  select s.id, $3, 'recebida', $4, nullif($5, ''), nullif($6, '') from s
  on conflict (mensagem_externa) do nothing
  returning id
), e as (
  insert into atom_rec.evento (tipo, contato_externo, sessao_id, detalhe)
  select x.tipo, $2, (select id from s), coalesce(x.detalhe, '{}'::jsonb)
    from jsonb_to_recordset($9::jsonb) as x(tipo text, detalhe jsonb)
  returning 1
), dup as (
  insert into atom_rec.evento (tipo, contato_externo, sessao_id, detalhe)
  select 'duplicada', $2, s.id, '{}'::jsonb from s where not exists (select 1 from m)
  returning 1
)
select (select id from s) as sessao_id, (select id from m) as mensagem_id, (select count(*) from e) + (select count(*) from dup) as eventos;""",
        "[ $('Classificar').first().json.conversa_externa, $('Classificar').first().json.contato_externo, "
        "$('Classificar').first().json.mensagem_externa, $('Classificar').first().json.origem, $('Classificar').first().json.conteudo, "
        "$('Classificar').first().json.midia_externa, $('Classificar').first().json.marcar_humano, $('Classificar').first().json.gravar, "
        "JSON.stringify($('Classificar').first().json.eventos) ]"), cred=CRED_PG, pos=[xr + 1200, -400])
    w.no('Preparar os envios', 'n8n-nodes-base.code', 2, code(r"""
const k = $('Classificar').first().json;
const d = $('Decidir').first().json;
const g = $json;
return [{ json: {
  mensagens: k.envios.map((m) => ({ ...m, sessao_id: m.tipo === 'alerta' ? null : g.sessao_id })),
  ensaio: k.ensaio === true, instancia: d.instancia, partes_maximas: d.partes_maximas,
  numero_alertas: d.numero_alertas, sessao_id: g.sessao_id, mensagem_id: g.mensagem_id,
  seguir: k.seguir === true && g.mensagem_id != null,
} }];"""), pos=[xr + 1440, -400])
    w.no('Envios fixos?', 'n8n-nodes-base.if', 2.2, se('$json.mensagens.length > 0'), pos=[xr + 1680, -400])
    w.no('Envio fixo', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ids.get('envio', 'pendente')),
         pos=[xr + 1920, -480], alwaysOutputData=True)
    w.no('Segue para o núcleo?', 'n8n-nodes-base.if', 2.2, se("$('Preparar os envios').first().json.seguir === true"),
         pos=[xr + 2160, -400])
    w.no('Janela de silêncio', 'n8n-nodes-base.wait', 1.1, {
        'resume': 'timeInterval', 'amount': "={{ Number($('Decidir').first().json.cfg.janela_segundos) || 10 }}",
        'unit': 'seconds'}, pos=[xr + 2400, -400], webhookId='b3c1d2e4-6a7b-4c8d-9e0f-1a2b3c4d5e6f')
    w.no('Conferir a janela', 'n8n-nodes-base.postgres', 2.6, sql("""
select exists (select 1 from recepcao.mensagem where sessao_id = $1::bigint and direcao = 'recebida' and id > $2::bigint) as mais_nova,
       exists (select 1 from recepcao.mensagem where sessao_id = $1::bigint and direcao = 'recebida'
                  and processada_em is null and conteudo is not null) as pendentes,
       coalesce((select digitando_ate > now() from atom_rec.sessao_canal where sessao_id = $1::bigint), false) as digitando,
       coalesce((select atribuida_a_humano from recepcao.sessao where id = $1::bigint), true) as com_humano;""",
        "[ $('Preparar os envios').first().json.sessao_id, $('Preparar os envios').first().json.mensagem_id ]"),
         cred=CRED_PG, pos=[xr + 2640, -400])
    w.no('Responder agora?', 'n8n-nodes-base.code', 2, code(r"""
// Só a execução da mensagem mais nova responde. Enquanto o cliente digita, espera mais uma janela, até o máximo.
const j = $json;
const passou = (Date.now() - $('Ler o evento').first().json.recebido_em) / 1000;
const max = Number($('Decidir').first().json.cfg.espera_maxima_segundos) || 45;
let rota = 'parar';
if (!j.mais_nova && j.pendentes && !j.com_humano) rota = j.digitando && passou < max ? 'esperar' : 'responder';
return [{ json: { ...j, rota, passou: Math.round(passou) } }];"""), pos=[xr + 2880, -400])
    w.no('Janela', 'n8n-nodes-base.switch', 3.2, rotas('$json.rota', ['responder', 'esperar']), pos=[xr + 3120, -400])
    w.no('Preparar o núcleo', 'n8n-nodes-base.code', 2, code(r"""
// Reprocessamento: o Núcleo responde a todas as mensagens ainda não processadas da conversa. No máximo 3 rodadas.
if ($runIndex >= 3) return [];
const k = $('Classificar').first().json;
// Ensaio do caso T19: entrada incompleta faz o Núcleo falhar, para testar a passagem à equipe.
const sob = $('Ler o evento').first().json.sobrepor || {};
const forcar = k.ensaio === true && sob.forcar_erro_nucleo === true;
// Ensaio dos despachos (T13 a T17): ferramentas reais numa conversa teste-, para gravar os registros de recepcao.
const reais = k.ensaio === true && sob.ferramentas_reais === true;
return [{ json: { conversa_externa: k.conversa_externa, contato_externo: forcar ? '' : k.contato_externo, telefone: k.telefone,
  mensagens: [], reprocessar: true, simular_ferramentas: k.ensaio === true && !reais } }];"""), pos=[xr + 3360, -400])
    w.no('Núcleo', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(NUCLEO), pos=[xr + 3600, -400],
         onError='continueErrorOutput')
    w.no('Preparar a resposta', 'n8n-nodes-base.code', 2, code(r"""
const s = $json;
const k = $('Classificar').first().json;
const p = $('Preparar os envios').first().json;
const resposta = String(s.resposta || '').trim();
const mensagens = [];
if (resposta && !['ocupada', 'sem_mensagens', 'silencioso'].includes(s.resultado)) {
  mensagens.push({ telefone: k.telefone, texto: resposta, tipo: 'resposta', contato_externo: k.contato_externo, sessao_id: s.sessao_id || p.sessao_id, turno_id: s.turno_id || null });
}
const transferida = s.transferida === true && ['enviado', 'transferido', 'barrado', 'degradado'].includes(s.resultado);
if (transferida && p.numero_alertas) {
  mensagens.push({ telefone: p.numero_alertas, texto: 'ATOM · Recepção: uma conversa foi passada para a equipe pelo agente. A tarefa com a ficha segue para o AutoJur.', tipo: 'alerta', contato_externo: 'interno' });
}
return [{ json: { mensagens, ensaio: k.ensaio === true, instancia: p.instancia, partes_maximas: p.partes_maximas,
  resultado: s.resultado, pendentes: Number(s.pendentes || 0) } }];"""), pos=[xr + 3840, -480])
    w.no('Envio da resposta', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ids.get('envio', 'pendente')),
         pos=[xr + 4080, -480], alwaysOutputData=True)
    w.no('Mais mensagens?', 'n8n-nodes-base.if', 2.2,
         se("$('Preparar a resposta').last().json.pendentes > 0 && $('Preparar a resposta').last().json.resultado !== 'ocupada'"),
         pos=[xr + 4320, -480])
    w.no('Falha do núcleo', 'n8n-nodes-base.code', 2, code(r"""
const k = $('Classificar').first().json;
const p = $('Preparar os envios').first().json;
const mensagens = [{ telefone: k.telefone, texto: 'Recebemos a sua mensagem. Ela foi encaminhada para a nossa equipe, que dará continuidade ao seu atendimento. Permanecemos à disposição.', tipo: 'padrao', contato_externo: k.contato_externo, sessao_id: p.sessao_id }];
if (p.numero_alertas) mensagens.push({ telefone: p.numero_alertas, texto: 'ATOM · Recepção: o agente falhou ao responder uma conversa, que passou para a equipe.', tipo: 'alerta', contato_externo: 'interno' });
const e = $json.error;
return [{ json: { mensagens, ensaio: k.ensaio === true, instancia: p.instancia, partes_maximas: p.partes_maximas, sessao_id: p.sessao_id,
  contato_externo: k.contato_externo, erro: String((e && (e.message || e)) || 'falha no Núcleo').slice(0, 120) } }];"""),
         pos=[xr + 3840, -300])
    w.no('Passar à equipe', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (
  update recepcao.sessao set atribuida_a_humano = true, atualizada_em = now()
   where id = $1::bigint and not atribuida_a_humano
  returning id
), e as (
  insert into atom_rec.evento (tipo, contato_externo, sessao_id, detalhe)
  values ('erro', $2, $1::bigint, jsonb_build_object('no', 'Núcleo', 'mensagem', $3, 'execucao', $4))
  returning 1
)
select (select count(*) from u) as passadas;""",
        "[ $json.sessao_id, $json.contato_externo, $json.erro, String($execution.id) ]"), cred=CRED_PG,
         pos=[xr + 4080, -300])
    w.no('Montar o envio da falha', 'n8n-nodes-base.code', 2, code(r"""
return [{ json: $('Falha do núcleo').first().json }];"""), pos=[xr + 4320, -300])
    w.no('Envio da falha', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ids.get('envio', 'pendente')),
         pos=[xr + 4560, -300], alwaysOutputData=True)
    # Registro de auditoria na hora (o agendamento de 5 min do Coletor fica de reserva). Só fatos, sem texto.
    w.no('Registrar na hora', 'n8n-nodes-base.postgres', 2.6, sql("select atom_rec.coletar(500) as coletado;"),
         cred=CRED_PG, pos=[xr + 4800, -400], onError='continueRegularOutput')
    # 1 · humano (eco do envio ou resposta do celular do escritório) e 2 · comando
    ATRIBUIR = """
with ct as (select atom_rec.contato_id($1, $2, $3, null) as contato),
cv as (select (case when $4::boolean then 'teste-' else '' end) || contato as conversa, contato from ct),
nosso as (select exists (select 1 from atom_rec.envio where mensagem_evolution = $5) as v),
s as (
  insert into recepcao.sessao (conversa_externa, contato_externo, ultima_mensagem_em, atribuida_a_humano)
  select cv.conversa, cv.contato, now(), $6::boolean from cv, nosso where $7::boolean or not nosso.v
  on conflict (conversa_externa) where encerrada_em is null
  do update set atribuida_a_humano = excluded.atribuida_a_humano, ultima_mensagem_em = now(), atualizada_em = now()
  returning id
), e as (
  insert into atom_rec.evento (tipo, contato_externo, sessao_id, detalhe)
  select case when $7::boolean then 'comando' else 'humano_assumiu' end, cv.contato, s.id,
         jsonb_build_object('comando', nullif($8, ''), 'ensaio', $4::boolean)
    from cv, s
  returning 1
)
select (select v from nosso) as nosso, (select id from s) as sessao_id;"""
    w.no('Esperar o eco', 'n8n-nodes-base.wait', 1.1, {'resume': 'timeInterval', 'amount': 8, 'unit': 'seconds'},
         pos=[xr + 240, -150], webhookId='c4d2e3f5-7b8c-4d9e-8f10-2b3c4d5e6f70')
    w.no('Equipe respondeu', 'n8n-nodes-base.postgres', 2.6, sql(ATRIBUIR,
        "[ $('Decidir').first().json.telefone, $('Ler o evento').first().json.jid || '', $('Ler o evento').first().json.lid || '', "
        "$('Decidir').first().json.ensaio === true, $('Ler o evento').first().json.id, true, false, '' ]"),
         cred=CRED_PG, pos=[xr + 480, -150])
    w.no('Comando', 'n8n-nodes-base.postgres', 2.6, sql(ATRIBUIR,
        "[ $json.telefone, $('Ler o evento').first().json.jid || '', $('Ler o evento').first().json.lid || '', "
        "$json.ensaio === true, $('Ler o evento').first().json.id, $('Ler o evento').first().json.comando === 'pausar', true, "
        "$('Ler o evento').first().json.comando ]"), cred=CRED_PG, pos=[xr + 240, 0])
    # 3 · presença
    w.no('Cliente digitando', 'n8n-nodes-base.postgres', 2.6, sql("""
insert into atom_rec.sessao_canal (sessao_id, contato_externo, digitando_ate, atualizado_em)
select s.id, s.contato_externo, case when $3::boolean then now() + interval '12 seconds' else now() end, now()
  from recepcao.sessao s
 where s.conversa_externa = (case when $2::boolean then 'teste-' else '' end)
                            || (select c.contato_externo from atom_rec.contato c where c.telefone = $1)
   and s.encerrada_em is null
on conflict (sessao_id) do update set digitando_ate = excluded.digitando_ate, atualizado_em = now()
returning sessao_id;""", "[ $json.telefone, $json.ensaio === true, $('Ler o evento').first().json.digitando === true ]"),
         cred=CRED_PG, pos=[xr + 240, 150])
    # 4 · evento
    w.no('Registrar o evento', 'n8n-nodes-base.postgres', 2.6, sql("""
insert into atom_rec.evento (tipo, detalhe) values ($1, $2::jsonb) returning id;""",
        "[ $json.evento.tipo, JSON.stringify($json.evento.detalhe || {}) ]"), cred=CRED_PG, pos=[xr + 240, 300])

    w.cadeia('Webhook da Evolution', 'Ler o evento', 'Relevante?', 'Estado', 'Decidir', 'Rota')
    w.liga('Rota', 'Contexto', 0)
    w.liga('Rota', 'Esperar o eco', 1)
    w.liga('Rota', 'Comando', 2)
    w.liga('Rota', 'Cliente digitando', 3)
    w.liga('Rota', 'Registrar o evento', 4)
    w.cadeia('Contexto', 'Classificar', 'Especificação', 'Encerrar sessões inativas', 'Gravar a mensagem',
             'Preparar os envios', 'Envios fixos?')
    w.liga('Envios fixos?', 'Envio fixo', 0)
    w.liga('Envios fixos?', 'Segue para o núcleo?', 1)
    w.liga('Envio fixo', 'Segue para o núcleo?')
    w.liga('Segue para o núcleo?', 'Janela de silêncio', 0)
    w.cadeia('Janela de silêncio', 'Conferir a janela', 'Responder agora?', 'Janela')
    w.liga('Janela', 'Preparar o núcleo', 0)
    w.liga('Janela', 'Janela de silêncio', 1)
    w.liga('Preparar o núcleo', 'Núcleo')
    w.liga('Núcleo', 'Preparar a resposta', 0)
    w.liga('Núcleo', 'Falha do núcleo', 1)
    w.cadeia('Preparar a resposta', 'Envio da resposta', 'Mais mensagens?')
    w.liga('Mais mensagens?', 'Preparar o núcleo', 0)
    w.liga('Mais mensagens?', 'Registrar na hora', 1)
    w.cadeia('Falha do núcleo', 'Passar à equipe', 'Montar o envio da falha', 'Envio da falha', 'Registrar na hora')
    w.liga('Esperar o eco', 'Equipe respondeu')
    return w.json(ajustes(ids, 900))


# --------------------------------------------------------------------------------------------------------------------
# Conexão: a cada 5 minutos consulta o estado da instância; alerta só queda confirmada (duas checagens seguidas fora)
# e a volta dessa queda.
# --------------------------------------------------------------------------------------------------------------------
def conexao(ids):
    w = WF('ATOM · REC · Conexão', '## ATOM · REC · Conexão\n\nA cada 5 minutos consulta connectionState na Evolution. '
           'Grava em atom_rec.evento quando o estado muda. Só alerta o número interno quando o WhatsApp continua fora '
           'na checagem seguinte (queda confirmada) e avisa a volta só dessas quedas; as piscadas de reconexão que se '
           'resolvem sozinhas ficam só no registro. Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('A cada 5 minutos', 'n8n-nodes-base.scheduleTrigger', 1.2,
         {'rule': {'interval': [{'field': 'minutes', 'minutesInterval': 5}]}})
    w.no('Último estado', 'n8n-nodes-base.postgres', 2.6, sql("""
select (select detalhe from atom_rec.evento
         where tipo = 'conexao' and detalhe ->> 'origem' = 'consulta' order by id desc limit 1) as ultimo,
       (select valor #>> '{}' from atom_rec.config where chave = 'numero_alertas') as numero,
       (select valor #>> '{}' from atom_rec.config where chave = 'instancia_evolution') as instancia;"""), cred=CRED_PG)
    w.no('Consultar a Evolution', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'GET',
        'url': '={{ "' + EVOLUTION + '/instance/connectionState/" + encodeURIComponent($json.instancia || "Hostins Schramm") }}',
        'authentication': 'genericCredentialType', 'genericAuthType': 'httpHeaderAuth',
        'options': {'timeout': 20000}}, cred=CRED_EVO, onError='continueRegularOutput', retryOnFail=True, maxTries=2,
        waitBetweenTries=5000)
    w.no('Mudou?', 'n8n-nodes-base.code', 2, code(r"""
// Só avisa queda confirmada: fora em duas checagens seguidas. As "piscadas" de reconexão do WhatsApp Web
// (connecting por segundos, várias vezes ao dia) ficam só no registro. A volta só é avisada se a queda foi avisada.
const u = $('Último estado').first().json;
const r = $json || {};
const estado = String(((r.instance || {}).state) || (r.error ? 'sem_resposta' : 'desconhecido'));
const ant = (u.ultimo && typeof u.ultimo === 'object') ? u.ultimo : {};
const ultimo = ant.estado || null;
const avisado = ant.avisado === true;
const agora = new Date().toISOString();
const fora = estado !== 'open';
const antesFora = ultimo !== null && ultimo !== 'open';
const msg = (texto) => (u.numero ? [{ telefone: u.numero, tipo: 'alerta', contato_externo: 'interno', texto }] : []);
let gravar = estado !== ultimo, novoAvisado = false, desde = null, mensagens = [];
if (fora && !antesFora) {
  desde = agora;                                    // primeira checagem fora: só registra e espera a próxima
} else if (fora && antesFora) {
  desde = ant.desde || agora;
  novoAvisado = true;
  if (!avisado) {                                   // continua fora na checagem seguinte: queda confirmada
    gravar = true;
    const min = Math.max(5, Math.round((Date.parse(agora) - Date.parse(desde)) / 60000));
    mensagens = msg('ATOM · Recepção: o WhatsApp do escritório está desconectado há ' + min + ' min (estado: ' + estado + '). O agente não recebe nem responde até reconectar.');
  }
} else if (!fora && antesFora && avisado) {         // voltou de uma queda que foi avisada
  const min = ant.desde ? Math.round((Date.parse(agora) - Date.parse(ant.desde)) / 60000) : 0;
  mensagens = msg('ATOM · Recepção: o WhatsApp do escritório voltou a ficar conectado' + (min > 0 ? ' (ficou fora cerca de ' + min + ' min).' : '.'));
}
if (!gravar) return [];
return [{ json: { estado, ultimo, avisado: novoAvisado, desde, mensagens, ensaio: false, instancia: u.instancia, partes_maximas: 1 } }];"""))
    w.no('Gravar o estado', 'n8n-nodes-base.postgres', 2.6, sql("""
insert into atom_rec.evento (tipo, detalhe)
values ('conexao', jsonb_strip_nulls(jsonb_build_object('estado', $1, 'anterior', nullif($2, ''), 'origem', 'consulta',
        'avisado', $3::boolean, 'desde', nullif($4, '')))) returning id;""",
        "[ $json.estado, $json.ultimo || '', $json.avisado === true, $json.desde || '' ]"), cred=CRED_PG)
    w.no('Alertar?', 'n8n-nodes-base.if', 2.2, se("$('Mudou?').first().json.mensagens.length > 0"))
    w.no('Montar o alerta', 'n8n-nodes-base.code', 2, code("return [{ json: $('Mudou?').first().json }];"))
    w.no('Envio do alerta', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ids.get('envio', 'pendente')))
    w.cadeia('A cada 5 minutos', 'Último estado', 'Consultar a Evolution', 'Mudou?', 'Gravar o estado', 'Alertar?',
             'Montar o alerta', 'Envio do alerta')
    return w.json(ajustes(ids, 120))


# --------------------------------------------------------------------------------------------------------------------
# Auditoria: webhook com segredo; só consultas fixas de leitura, pelo usuário do agente (sem delete).
# --------------------------------------------------------------------------------------------------------------------
AUD_CONTATO = """
with c as (select contato_externo from atom_rec.contato where telefone = $1),
s as (select * from recepcao.sessao where contato_externo = (select contato_externo from c))
select jsonb_build_object(
  'contato', (select contato_externo from c),
  'sessoes', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'conversa', left(conversa_externa, 9),
               'humano', atribuida_a_humano, 'encerrada', encerrada_em is not null) order by id), '[]'::jsonb) from s),
  'recebidas', (select count(*) from recepcao.mensagem where sessao_id in (select id from s) and direcao = 'recebida'),
  'recebidas_pendentes', (select count(*) from recepcao.mensagem where sessao_id in (select id from s)
                            and direcao = 'recebida' and processada_em is null),
  'recebidas_midia', (select count(*) from recepcao.mensagem where sessao_id in (select id from s) and midia_externa is not null),
  'enviadas_agente', (select count(*) from recepcao.mensagem where sessao_id in (select id from s) and direcao = 'enviada'),
  'turnos', (select coalesce(jsonb_agg(jsonb_build_object('id', t.id, 'resultado', t.resultado, 'simuladas', t.ferramentas_simuladas,
               'custo', t.custo_estimado_brl) order by t.id), '[]'::jsonb) from recepcao.turno t where t.sessao_id in (select id from s)),
  'envios', (select coalesce(jsonb_agg(jsonb_build_object('tipo', tipo, 'parte', parte, 'situacao', situacao,
               'texto', left(conteudo, 60)) order by id), '[]'::jsonb)
               from atom_rec.envio where contato_externo = (select contato_externo from c)),
  'eventos', (select coalesce(jsonb_agg(jsonb_build_object('tipo', tipo, 'detalhe', detalhe) order by id), '[]'::jsonb)
               from atom_rec.evento where contato_externo = (select contato_externo from c)),
  'alertas_10min', (select count(*) from atom_rec.envio where contato_externo = 'interno' and criado_em > now() - interval '10 minutes'),
  'ferramentas', (select coalesce(jsonb_agg(jsonb_build_object('nome', f.nome, 'sucesso', f.sucesso) order by f.id), '[]'::jsonb)
               from recepcao.ferramenta_chamada f join recepcao.turno t on t.id = f.turno_id where t.sessao_id in (select id from s)),
  'registros', jsonb_build_object(
               'triagem', (select count(*) from recepcao.triagem where sessao_id in (select id from s)),
               'documento', (select coalesce(jsonb_agg(situacao), '[]'::jsonb) from recepcao.documento where sessao_id in (select id from s)),
               'pre_agendamento', (select coalesce(jsonb_agg(situacao), '[]'::jsonb) from recepcao.pre_agendamento where sessao_id in (select id from s)),
               'solicitacao', (select coalesce(jsonb_agg(situacao), '[]'::jsonb) from recepcao.solicitacao where sessao_id in (select id from s))),
  'despachos', (select coalesce(jsonb_agg(jsonb_build_object('origem', d.origem, 'situacao', d.situacao, 'tentativas', d.tentativas,
               'erro', left(d.erro, 160), 'tarefa', d.tarefa_autojur, 'ged', d.ged_autojur, 'compromisso', d.compromisso_autojur,
               'pessoa', d.pessoa_autojur, 'pasta', d.pasta_autojur,
               'link', case when x.conversa_externa like 'teste-%' then d.link_token end) order by d.id), '[]'::jsonb)
               from atom_rec.despacho d join s x on x.id = d.sessao_id),
  -- Ficha de memória só de contato fictício (DDD 00), para o teste T12.
  'ficha', case when $1 like '5500%' then atom_rec.ficha_contato((select contato_externo from c)) end,
  'eventos_sem_contato_10min', (select coalesce(jsonb_object_agg(tipo, n), '{}'::jsonb) from (
               select tipo, count(*) n from atom_rec.evento where contato_externo is null
                  and criado_em > now() - interval '10 minutes' group by tipo) x)
) as r;"""

AUD_ESTRUTURA = """
select jsonb_agg(x order by x.tabela) as r from (
  select c.table_name as tabela, string_agg(c.column_name || ':' || c.data_type, ', ' order by c.ordinal_position) as colunas,
         (select string_agg(pg_get_constraintdef(k.oid), ' | ') from pg_constraint k
           where k.conrelid = (c.table_schema || '.' || c.table_name)::regclass and k.contype in ('c', 'u')) as regras
    from information_schema.columns c
   where c.table_schema = 'recepcao'
     and c.table_name in ('sessao', 'mensagem', 'turno', 'ferramenta_chamada', 'solicitacao', 'documento', 'triagem', 'pre_agendamento')
   group by c.table_schema, c.table_name) x;"""

AUD_DESPACHO = """
select coalesce(jsonb_agg(x order by x.id desc), '[]'::jsonb) as r from (
  select d.id, d.origem, d.registro_id, d.situacao, d.tentativas, left(d.erro, 160) as erro, d.tarefa_autojur, d.pessoa_autojur,
         d.pasta_autojur, d.ged_autojur, d.compromisso_autojur, d.trava_ate > now() as travado, d.atualizado_em,
         s.conversa_externa like 'teste-%' as teste
    from atom_rec.despacho d join recepcao.sessao s on s.id = d.sessao_id
   order by d.id desc limit 30) x;"""

AUD_GERAL = """
select jsonb_build_object(
  'gasto_mes_brl', (select coalesce(sum(custo_estimado_brl), 0) from recepcao.turno
                     where iniciado_em >= (date_trunc('month', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo'))
                 + (select coalesce(sum(custo_estimado_brl), 0) from atom_rec.memoria_sessao
                     where gerado_em >= (date_trunc('month', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo')),
  'memoria', (select jsonb_build_object('resumos', count(*), 'ultimo', max(gerado_em),
                     'situacoes', (select coalesce(jsonb_object_agg(situacao, n), '{}'::jsonb)
                                     from (select situacao, count(*) n from atom_rec.memoria_sessao group by situacao) y))
                from atom_rec.memoria_sessao),
  'config', (select jsonb_object_agg(chave, valor) from atom_rec.config where chave <> 'numero_alertas'),
  'numeros_liberados', (select count(*) from atom_rec.numero_liberado where ativo),
  'envios_24h', (select coalesce(jsonb_object_agg(situacao, n), '{}'::jsonb) from (
                  select situacao, count(*) n from atom_rec.envio where criado_em > now() - interval '24 hours' group by 1) x),
  'eventos_24h', (select coalesce(jsonb_object_agg(tipo, n), '{}'::jsonb) from (
                  select tipo, count(*) n from atom_rec.evento where criado_em > now() - interval '24 hours' group by 1) x),
  'sessoes_wa_abertas', (select count(*) from recepcao.sessao where conversa_externa like 'wa-%' and encerrada_em is null),
  'sessoes_wa_fora_da_lista', (select count(*) from recepcao.sessao s join atom_rec.contato c on c.contato_externo = s.contato_externo
                  where s.conversa_externa like 'wa-%' and s.encerrada_em is null
                    and not exists (select 1 from atom_rec.numero_liberado n where n.telefone = c.telefone and n.ativo)),
  'pendentes_wa_15min', (select count(*) from recepcao.mensagem m join recepcao.sessao s on s.id = m.sessao_id
                  where s.conversa_externa like 'wa-%' and not s.atribuida_a_humano and m.direcao = 'recebida'
                    and m.processada_em is null and m.conteudo is not null and m.criada_em < now() - interval '15 minutes'),
  'resumos_com_padrao_sensivel', (select count(*) from atom_rec.memoria_sessao
                  where resumo ~ '[0-9]{3}\\.?[0-9]{3}\\.?[0-9]{3}-?[0-9]{2}' or resumo ~ '[0-9]{2}/[0-9]{2}/[0-9]{2,4}'),
  'despachos', (select coalesce(jsonb_object_agg(situacao, n), '{}'::jsonb) from (
                  select situacao, count(*) n from atom_rec.despacho group by 1) x),
  'erros_24h', (select count(*) from atom_rec.evento where tipo = 'erro' and criado_em > now() - interval '24 hours'),
  'erros_recentes', (select coalesce(jsonb_agg(jsonb_build_object('em', criado_em, 'contato', contato_externo is not null,
                       'workflow', detalhe ->> 'workflow', 'no', detalhe ->> 'no', 'mensagem', left(detalhe ->> 'mensagem', 140))
                       order by id desc), '[]'::jsonb)
                       from (select * from atom_rec.evento where tipo = 'erro' order by id desc limit 10) e)
) as r;"""


AUD_REGISTRO = """
with c as (select contato_externo from atom_rec.contato where telefone = nullif($1, '')),
r as (
  select g.* from atom_rec.registro g
   where g.em >= coalesce(nullif($2, '')::timestamptz, now() - interval '24 hours')
     and g.em <  coalesce(nullif($3, '')::timestamptz, now() + interval '1 minute')
     and (nullif($1, '') is null or g.contato_externo = (select contato_externo from c))
     and (nullif($4, '') is null or g.ator = $4)
     and (nullif($5, '') is null or g.acao like $5 || '%')
   order by g.id desc
   limit least(greatest(coalesce(nullif($6, '')::int, 200), 1), 500)
)
select jsonb_build_object(
  'linhas', (select count(*) from r),
  'por_ator_acao', (select coalesce(jsonb_object_agg(k, n), '{}'::jsonb)
                      from (select ator || ' · ' || acao as k, count(*) as n from r group by 1) x),
  'registro', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'em', em, 'ator', ator, 'acao', acao, 'recurso', recurso,
                 'recurso_id', recurso_id, 'contato', left(contato_externo, 9), 'sessao', sessao_id, 'workflow', workflow,
                 'resultado', resultado, 'detalhe', detalhe) order by id), '[]'::jsonb) from r),
  'coletor', (select jsonb_object_agg(fonte, jsonb_build_object('ate', ultimo_id, 'em', atualizado_em)) from atom_rec.registro_marca),
  'total_no_livro', (select count(*) from atom_rec.registro)
) as r;"""

def auditoria(ids):
    w = WF('ATOM · REC · Auditoria', '## ATOM · REC · Auditoria\n\nWebhook com segredo (x-atom-token). Só consultas '
           'fixas de leitura, pelo usuário do agente: ?consulta=geral, estrutura, despacho, contato&telefone=… (testes) ou '
           'registro (livro de auditoria; filtros telefone, desde, ate, ator, acao, limite). Devolve números e marcas, sem telefone. Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('Pedido', 'n8n-nodes-base.webhook', 2, {'httpMethod': 'GET', 'path': 'atom-rec-auditoria',
                                                 'authentication': 'headerAuth', 'responseMode': 'lastNode',
                                                 'options': {}}, cred=CRED_AUD,
         webhookId='d5e3f4a6-8c9d-4e0f-9a21-3c4d5e6f7081')
    w.no('Consulta', 'n8n-nodes-base.switch', 3.2, rotas('$json.query.consulta', ['geral', 'contato', 'estrutura', 'despacho', 'registro']))
    xr = w.x
    w.no('Geral', 'n8n-nodes-base.postgres', 2.6, sql(AUD_GERAL), cred=CRED_PG, pos=[xr + 240, -100])
    w.no('Contato', 'n8n-nodes-base.postgres', 2.6, sql(AUD_CONTATO, "[ String($json.query.telefone || '').replace(/\\D/g, '') ]"),
         cred=CRED_PG, pos=[xr + 240, 100])
    w.no('Estrutura', 'n8n-nodes-base.postgres', 2.6, sql(AUD_ESTRUTURA), cred=CRED_PG, pos=[xr + 240, 300])
    w.no('Despachos', 'n8n-nodes-base.postgres', 2.6, sql(AUD_DESPACHO), cred=CRED_PG, pos=[xr + 240, 500])
    w.no('Registro', 'n8n-nodes-base.postgres', 2.6, sql(AUD_REGISTRO,
         "[ String($json.query.telefone || '').replace(/\\D/g, ''), String($json.query.desde || ''), "
         "String($json.query.ate || ''), String($json.query.ator || ''), String($json.query.acao || ''), "
         "String($json.query.limite || '') ]"), cred=CRED_PG, pos=[xr + 240, 700])
    w.cadeia('Pedido', 'Consulta')
    w.liga('Consulta', 'Estrutura', 2)
    w.liga('Consulta', 'Despachos', 3)
    w.liga('Consulta', 'Registro', 4)
    w.liga('Consulta', 'Geral', 0)
    w.liga('Consulta', 'Contato', 1)
    return w.json(ajustes(ids, 60))


# --------------------------------------------------------------------------------------------------------------------
# Operação: webhook com segredo e ações fixas (liberar ou bloquear número, número de alertas, ligar ou desligar).
# --------------------------------------------------------------------------------------------------------------------
def operacao(ids):
    w = WF('ATOM · REC · Operação', '## ATOM · REC · Operação\n\nWebhook com segredo (x-atom-token). Só ações fixas, '
           'parametrizadas: acao=liberar (telefone, rotulo), bloquear (telefone), alertas (telefone), agente (ligado), '
           'cadencia (retomada, lembrete: liga ou desliga cada um). '
           'Devolve a contagem do que mudou, sem telefone. Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('Pedido', 'n8n-nodes-base.webhook', 2, {'httpMethod': 'POST', 'path': 'atom-rec-operacao',
                                                 'authentication': 'headerAuth', 'responseMode': 'lastNode',
                                                 'options': {}}, cred=CRED_AUD,
         webhookId='e6f4a5b7-9d0e-4f1a-8b32-4d5e6f708192')
    w.no('Ação', 'n8n-nodes-base.switch', 3.2, rotas('$json.body.acao', ['liberar', 'bloquear', 'alertas', 'agente', 'cadencia']))
    xr = w.x
    w.no('Liberar', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (
  insert into atom_rec.numero_liberado (telefone, rotulo, ativo) values ($1, left($2, 60), true)
  on conflict (telefone) do update set ativo = true, rotulo = excluded.rotulo
  returning 1
)
select (select count(*) from u) as alterados, (select count(*) from atom_rec.numero_liberado where ativo and telefone <> $1) + 1 as liberados;""",
        "[ String($json.body.telefone || '').replace(/\\D/g, ''), String($json.body.rotulo || 'teste') ]"),
         cred=CRED_PG, pos=[xr + 240, -240])
    w.no('Bloquear', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (update atom_rec.numero_liberado set ativo = false where telefone = $1 and ativo returning 1)
select (select count(*) from u) as alterados, (select count(*) from atom_rec.numero_liberado where ativo and telefone <> $1) as liberados;""",
        "[ String($json.body.telefone || '').replace(/\\D/g, '') ]"), cred=CRED_PG, pos=[xr + 240, -80])
    w.no('Alertas', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (
  update atom_rec.config set valor = to_jsonb($1::text), atualizado_em = now()
   where chave = 'numero_alertas' and $1 ~ '^[0-9]{12,13}$'
  returning 1
)
select (select count(*) from u) as alterados;""", "[ String($json.body.telefone || '').replace(/\\D/g, '') ]"),
         cred=CRED_PG, pos=[xr + 240, 80])
    w.no('Agente', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (
  update atom_rec.config set valor = to_jsonb($1::boolean), atualizado_em = now() where chave = 'agente_ligado'
  returning valor
)
select (select valor from u) as agente_ligado;""", "[ $json.body.ligado === true ]"), cred=CRED_PG, pos=[xr + 240, 240])
    w.no('Cadência', 'n8n-nodes-base.postgres', 2.6, sql("""
with u as (
  update atom_rec.config
     set valor = to_jsonb(case chave when 'retomada_ligada' then $1::boolean else $2::boolean end), atualizado_em = now()
   where chave in ('retomada_ligada', 'lembrete_ligado')
  returning chave, valor
)
select (select jsonb_object_agg(chave, valor) from u) as cadencia;""",
        "[ $json.body.retomada === true, $json.body.lembrete === true ]"), cred=CRED_PG, pos=[xr + 240, 400])
    w.cadeia('Pedido', 'Ação')
    for i, n in enumerate(['Liberar', 'Bloquear', 'Alertas', 'Agente', 'Cadência']):
        w.liga('Ação', n, i)
    return w.json(ajustes(ids, 60))


GERADORES = [('vigia', vigia), ('envio', envio), ('entrada', entrada), ('conexao', conexao), ('auditoria', auditoria), ('operacao', operacao)]


def api(metodo, caminho, corpo=None):
    cmd = ['bash', os.path.join(COFRE, 'exec', 'n8n.sh'), 'vps', metodo, caminho]
    if corpo is not None:
        arq = os.path.join(COFRE, 'corpo.json')
        with open(arq, 'w') as f:
            json.dump(corpo, f, ensure_ascii=False)
        cmd.append(arq)
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except ValueError:
        return {'bruto': out[:500]}


def publicar(chave, wf, ids):
    os.makedirs(AQUI, exist_ok=True)
    if chave in ids:
        r = api('PUT', '/workflows/' + ids[chave], wf)
    else:
        r = api('POST', '/workflows', wf)
        if r.get('id'):
            ids[chave] = r['id']
            json.dump(ids, open(IDS, 'w'), indent=2)
    if not r.get('id'):
        print('FALHOU', chave, json.dumps(r, ensure_ascii=False)[:600])
        return None
    with open(os.path.join(AQUI, r['id'] + '__' + wf['name'].replace(' · ', '_').replace(' ', '_') + '.json'), 'w') as f:
        json.dump({k: r.get(k) for k in ('id', 'name', 'nodes', 'connections', 'settings')}, f, ensure_ascii=False, indent=1)
    print('ok', chave, r['id'], r.get('active'))
    return r['id']


if __name__ == '__main__':
    sys.path.insert(0, AQUI)
    import despacho_rec
    import rotina_rec
    GERADORES += [('despacho', despacho_rec.despacho), ('agendamento', despacho_rec.agendamento)] + rotina_rec.GERADORES
    pedidos = sys.argv[1:] or [c for c, _ in GERADORES]
    ids = carregar_ids()
    for chave, ger in GERADORES:
        if chave in pedidos:
            publicar(chave, ger(ids), ids)
