"""ATOM · ferramenta consultar_andamento (plano 08c, passo 5).

VPS · ATOM · REC · Ferramenta · consultar_andamento: subfluxo chamado só pelo REC · Agente · Núcleo (o mapa SUBFLUXOS do
Núcleo recebe este id pelo nucleo_patch.py). Mesmas travas do consultar_minhas_pastas do Dr. Fábio: cliente pessoa
física, identidade conferida agora (nível 2 dentro da validade), termo de IA assinado e pasta mostrada nesta conversa
(o pasta_id opaco que o consultar_minhas_pastas guardou em recepcao.sessao.pastas_oferecidas). O número CNJ sai da
recepcao.v_pasta, só se a pasta for do cliente verificado. A consulta vai ao Datajud do CNJ (API pública, chave pública
divulgada pelo CNJ, guardada numa credencial do n8n), com a mesma rota número CNJ -> tribunal do AJ · Baixas no
Tribunal (Dr. Fábio). Devolve as 10 últimas movimentações (data e nome). No registro de auditoria entra só a contagem.

Uso: python3 andamento_rec.py
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from montar_rec import WF, code, sql, se, ajustes, carregar_ids, publicar, CRED_PG  # noqa: E402

CRED_DATAJUD = {'httpHeaderAuth': {'id': 'd4zoGRrAw6vXxVBS', 'name': 'Datajud - chave pública do CNJ (ATOM)'}}

LER = """
with s as (
  select x.id, x.perfil, x.tipo_cliente, x.nivel_verificacao, x.pessoa_id, x.consentimento_ia, x.contato_externo,
         exists (select 1 from recepcao.verificacao_tentativa v
                  where v.sessao_id = x.id and v.resultado = 'confere'
                    and v.criada_em > now() - make_interval(mins => $2::int)) as verificada_agora,
         (select (e ->> 'pasta')::bigint
            from jsonb_array_elements(case when jsonb_typeof(x.pastas_oferecidas) = 'array' then x.pastas_oferecidas
                                           else '[]'::jsonb end) as e
           where e ->> 'pasta_id' = $3 limit 1) as pasta
    from recepcao.sessao x
   where x.id = $1::bigint
)
select s.perfil, s.tipo_cliente, s.nivel_verificacao, s.consentimento_ia, s.verificada_agora, s.contato_externo,
       s.pasta,
       (select coalesce(p.numero_cnj, p.numero_processo) from recepcao.v_pasta p
         where s.pasta is not null and p.pasta_id::text = s.pasta::text and p.cliente_pessoa_id = s.pessoa_id
         limit 1) as numero,
       exists (select 1 from recepcao.v_pasta p
                where s.pasta is not null and p.pasta_id::text = s.pasta::text and p.cliente_pessoa_id = s.pessoa_id) as do_cliente
  from s;"""

CONFERIR = r"""
// consultar_andamento · Conferir: as mesmas travas do consultar_minhas_pastas e a rota do tribunal pelo número CNJ.
// Rota copiada do AJ · Baixas no Tribunal (nó Montar Lotes por Tribunal), do Dr. Fábio.
const ent = $('Entrada').first().json;
const a = ent.argumentos || {};
const s = $input.first().json || {};
const UF = {'01':'ac','02':'al','03':'ap','04':'am','05':'ba','06':'ce','07':'dft','08':'es','09':'go','10':'ma','11':'mt','12':'ms','13':'mg','14':'pa','15':'pb','16':'pr','17':'pe','18':'pi','19':'rj','20':'rn','21':'rs','22':'ro','23':'rr','24':'sc','25':'se','26':'sp','27':'to'};
const MILITAR = {'13':'tjmmg','21':'tjmrs','26':'tjmsp'};
const TRF = {'01':1,'02':1,'03':1,'04':1,'05':1,'06':1};
function rota(cnj) {
  if (!cnj || cnj.length !== 20) return null;
  const j = cnj.charAt(13);
  const tr = cnj.substr(14, 2);
  if (j === '3') return 'stj';
  if (j === '4') return TRF[tr] ? 'trf' + String(Number(tr)) : null;
  if (j === '5') return tr === '00' ? 'tst' : 'trt' + String(Number(tr));
  if (j === '6') return tr === '00' ? 'tse' : (UF[tr] ? 'tre-' + UF[tr] : null);
  if (j === '7') return 'stm';
  if (j === '8') return UF[tr] ? 'tj' + UF[tr] : null;
  if (j === '9') return MILITAR[tr] || null;
  return null;
}
let resposta = null;
let url = null;
let corpo = null;
const cnj = String(s.numero || '').replace(/\D/g, '');
if (s.perfil !== 'cliente' || s.tipo_cliente !== 'pessoa_fisica' || Number(s.nivel_verificacao) < 2 || s.verificada_agora !== true) {
  resposta = { erro: 'nivel_insuficiente' };
} else if (s.consentimento_ia !== 'assinado') {
  resposta = { erro: 'consentimento_ia_ausente' };
} else if (!String(a.pasta_id || '').trim() || !s.pasta || s.do_cliente !== true) {
  resposta = { erro: 'pasta_nao_encontrada' };
} else if (cnj.length !== 20) {
  resposta = { erro: 'sem_numero_de_processo' };
} else if (!rota(cnj)) {
  resposta = { erro: 'indisponivel' };
} else {
  url = 'https://api-publica.datajud.cnj.jus.br/api_publica_' + rota(cnj) + '/_search';
  corpo = JSON.stringify({ size: 10, _source: ['numeroProcesso', 'grau', 'dataHoraUltimaAtualizacao', 'movimentos.nome', 'movimentos.dataHora'],
    query: { bool: { filter: [{ term: { 'numeroProcesso.keyword': cnj } }] } } });
}
return [{ json: { resposta, url, corpo, cnj, consultar: !resposta } }];"""

MONTAR = r"""
// consultar_andamento · Montar o resultado: junta os movimentos de todos os graus e devolve os 10 mais recentes.
// Algumas respostas do Datajud chegam sem charset e o n8n lê UTF-8 como GBK; a tabela abaixo (do AJ · Baixas no
// Tribunal, do Dr. Fábio) desfaz isso nos acentos.
const MOJ = {'谩':'á','脿':'à','芒':'â','茫':'ã','盲':'ä','茅':'é','猫':'è','锚':'ê','毛':'ë','铆':'í','矛':'ì','卯':'î','茂':'ï','贸':'ó','貌':'ò','么':'ô','玫':'õ','枚':'ö','煤':'ú','霉':'ù','没':'û','眉':'ü','莽':'ç','帽':'ñ','脕':'Á','脌':'À','脗':'Â','脙':'Ã','脛':'Ä','脡':'É','脠':'È','脢':'Ê','脣':'Ë','脥':'Í','脤':'Ì','脦':'Î','脧':'Ï','脫':'Ó','脪':'Ò','脭':'Ô','脮':'Õ','脰':'Ö','脷':'Ú','脵':'Ù','脹':'Û','脺':'Ü','脟':'Ç','脩':'Ñ','陋':'ª','潞':'º','掳':'°'};
const reparar = (t) => String(t || '').split('').map((c) => (MOJ[c] !== undefined ? MOJ[c] : c)).join('');
const c = $('Conferir').first().json;
const r = $input.first().json || {};
let body = r.body;
if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = null; } }
const ok = Number(r.statusCode) === 200 && body && body.hits;
let resultado;
if (!ok) {
  resultado = { erro: 'indisponivel' };
} else {
  const hits = (body.hits.hits || []).map((h) => h._source || {});
  if (!hits.length) {
    resultado = { erro: 'nao_encontrado' };
  } else {
    const movs = [];
    let ultima = null;
    for (const h of hits) {
      if (h.dataHoraUltimaAtualizacao && (!ultima || h.dataHoraUltimaAtualizacao > ultima)) ultima = h.dataHoraUltimaAtualizacao;
      for (const m of h.movimentos || []) {
        if (m && m.dataHora && m.nome) movs.push({ data: String(m.dataHora).slice(0, 10), descricao: reparar(m.nome), grau: h.grau || null });
      }
    }
    movs.sort((x, y) => (x.data < y.data ? 1 : x.data > y.data ? -1 : 0));
    const n = c.cnj;
    resultado = {
      numero_processo: n.substr(0, 7) + '-' + n.substr(7, 2) + '.' + n.substr(9, 4) + '.' + n.substr(13, 1) + '.' + n.substr(14, 2) + '.' + n.substr(16, 4),
      fonte: 'Datajud (CNJ), dados públicos do tribunal',
      atualizado_no_tribunal_em: ultima ? String(ultima).slice(0, 10) : null,
      movimentacoes: movs.slice(0, 10),
    };
  }
}
return [{ json: { resultado } }];"""

REGISTRAR = """
select atom_rec.registrar('agente', 'andamento_consultado', 'pasta', $1, $2, $3::bigint,
                          'ATOM · REC · Ferramenta · consultar_andamento', $4, $5,
                          jsonb_build_object('movimentacoes', $6::int, 'erro', nullif($7, ''))) as registro;"""

RESULTADO = r"""
// Devolve ao Núcleo o resultado; o número do processo mostrado entra nos números permitidos da conversa.
const c = $('Conferir').first().json;
const resultado = c.resposta || $('Montar o resultado').first().json.resultado;
const efeitos = resultado.numero_processo ? { numeros_permitidos: [resultado.numero_processo] } : {};
return [{ json: { resultado, efeitos } }];"""


def andamento(ids):
    w = WF('ATOM · REC · Ferramenta · consultar_andamento', '## ATOM · REC · Ferramenta · consultar_andamento\n\n'
           'Ferramenta do agente, chamada só pelo REC · Agente · Núcleo (patch ATOM, autorizado pelo Lucas em 14/12/2026). '
           'Mesmas travas do consultar_minhas_pastas: cliente pessoa física, identidade conferida agora, termo de IA '
           'assinado e pasta mostrada nesta conversa. Consulta o Datajud do CNJ (API pública) com a rota de tribunal do '
           'AJ · Baixas no Tribunal e devolve as 10 últimas movimentações. No registro de auditoria, só a contagem. '
           'Gerado por hsadv/n8n/atom/andamento_rec.py.')
    w.no('Entrada', 'n8n-nodes-base.executeWorkflowTrigger', 1.1, {'inputSource': 'passthrough'}, pos=[0, 0])
    w.no('Ler a sessão e a pasta', 'n8n-nodes-base.postgres', 2.6, sql(LER,
         "[ $('Entrada').first().json.sessao_id, $('Entrada').first().json.parametros.ferramentas.verificacao."
         "validade_nivel_2_minutos, String(($('Entrada').first().json.argumentos || {}).pasta_id || '') ]"),
         cred=CRED_PG, pos=[240, 0])
    w.no('Conferir', 'n8n-nodes-base.code', 2, code(CONFERIR), pos=[480, 0])
    w.no('Consultar?', 'n8n-nodes-base.if', 2.2, se('$json.consultar === true'), pos=[720, 0])
    w.no('Datajud', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'POST', 'url': '={{ $json.url }}', 'authentication': 'genericCredentialType',
        'genericAuthType': 'httpHeaderAuth', 'sendBody': True, 'contentType': 'raw',
        'rawContentType': 'application/json', 'body': '={{ $json.corpo }}',
        'options': {'timeout': 25000, 'response': {'response': {'fullResponse': True, 'neverError': True,
                                                                'responseFormat': 'autodetect'}}}},
        cred=CRED_DATAJUD, pos=[960, -100], onError='continueRegularOutput')
    w.no('Montar o resultado', 'n8n-nodes-base.code', 2, code(MONTAR), pos=[1200, -100])
    w.no('Registrar', 'n8n-nodes-base.postgres', 2.6, sql(REGISTRAR,
         "(() => { const c = $('Conferir').first().json; const s = $('Ler a sessão e a pasta').first().json; "
         "let r = c.resposta; if (!r) { try { r = $('Montar o resultado').first().json.resultado; } catch (e) { r = {}; } } "
         "return [ String(s.pasta || ''), s.contato_externo || '', $('Entrada').first().json.sessao_id, String($execution.id), "
         "r.erro ? 'falha' : 'ok', (r.movimentacoes || []).length, r.erro || '' ]; })()"),
         cred=CRED_PG, pos=[1440, 0], onError='continueRegularOutput')
    w.no('Resultado', 'n8n-nodes-base.code', 2, code(RESULTADO), pos=[1680, 0])
    w.cadeia('Entrada', 'Ler a sessão e a pasta', 'Conferir', 'Consultar?')
    w.liga('Consultar?', 'Datajud', 0)
    w.liga('Consultar?', 'Registrar', 1)
    w.cadeia('Datajud', 'Montar o resultado', 'Registrar', 'Resultado')
    return w.json(ajustes(ids, 60))


if __name__ == '__main__':
    ids = carregar_ids()
    publicar('andamento', andamento(ids), ids)
