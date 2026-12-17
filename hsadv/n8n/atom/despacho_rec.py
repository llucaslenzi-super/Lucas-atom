"""ATOM · geradores do despacho ao AutoJur e da confirmação de pré-agendamento (plano 08, E6). Usado por montar_rec.py."""
from montar_rec import WF, code, sql, se, chamar, rotas, ajustes, CRED_PG, CRED_EVO, EVOLUTION

AUTOJUR = 'https://hsadv.autojur.com.br/rest'
# Registros anteriores à ligação do despacho (os das baterias de ensaio de 11/12) não vão ao AutoJur.
DESDE = '2026-12-11 18:34:00+00'
CRED_AJ = {'httpCustomAuth': {'id': 'AJ3BFqnOEHKA1Qhi', 'name': 'AutoJur API - Integracao n8n'}}

ENFILEIRAR = """
with cfg as (select jsonb_object_agg(chave, valor) as c from atom_rec.config),
conv as (
  select s.id from recepcao.sessao s, cfg
   where s.conversa_externa like 'wa-%'
      or ((cfg.c ->> 'despacho_modo') = 'teste' and s.conversa_externa like 'teste-wa-%')
), ins as (
  insert into atom_rec.despacho (origem, registro_id, sessao_id, protocolo)
  select 'solicitacao', x.id, x.sessao_id, x.protocolo from recepcao.solicitacao x
   where x.sessao_id in (select id from conv) and x.situacao = 'registrada' and x.criada_em >= timestamptz '""" + DESDE + """'
  union all
  select 'documento', min(d.id), min(d.sessao_id), d.protocolo from recepcao.documento d
   where d.sessao_id in (select id from conv) and d.situacao in ('recebido', 'na_caixa') and d.criada_em >= timestamptz '""" + DESDE + """' group by d.protocolo
  union all
  select 'triagem', t.id, t.sessao_id, t.protocolo from recepcao.triagem t
   where t.sessao_id in (select id from conv) and t.criada_em > greatest(now() - interval '7 days', timestamptz '""" + DESDE + """')
  union all
  select 'pre_agendamento', p.id, p.sessao_id, null from recepcao.pre_agendamento p
   where p.sessao_id in (select id from conv) and p.situacao = 'pendente_confirmacao' and p.criada_em >= timestamptz '""" + DESDE + """'
  union all
  select 'transferencia', f.id, t.sessao_id, null from recepcao.ferramenta_chamada f join recepcao.turno t on t.id = f.turno_id
   where t.sessao_id in (select id from conv) and f.nome = 'transferir_para_humano' and f.sucesso and not t.ferramentas_simuladas
     and f.criada_em > greatest(now() - interval '7 days', timestamptz '""" + DESDE + """')
  on conflict (origem, registro_id) do nothing
  returning origem
)
select (select c from cfg) as cfg, (select count(*) from ins) as novos;"""

PEGAR = """
with d as (
  select * from atom_rec.despacho_pegar('solicitacao', $1, 5)
  union all select * from atom_rec.despacho_pegar('documento', $1, 5)
  union all select * from atom_rec.despacho_pegar('triagem', $1, 5)
  union all select * from atom_rec.despacho_pegar('pre_agendamento', $1, 5)
  union all select * from atom_rec.despacho_pegar('transferencia', $1, 5)
), x as (
  select d.id, d.origem, d.registro_id, d.sessao_id, d.protocolo, d.situacao, d.tentativas, d.link_token, d.responsavel,
         d.pessoa_autojur, d.pasta_autojur, d.tarefa_autojur,
         s.conversa_externa, s.perfil, s.primeiro_nome, s.pessoa_id, s.contato_externo, c.telefone,
         (select d2.pessoa_autojur from atom_rec.despacho d2 join recepcao.sessao s2 on s2.id = d2.sessao_id
           where s2.contato_externo = s.contato_externo and d2.pessoa_autojur is not null order by d2.id limit 1) as pessoa_do_contato,
         case d.origem
           when 'solicitacao' then (select to_jsonb(y) from (select tipo, descricao, pasta_id, advogado_mencionado, solicitante_terceiro
                                     from recepcao.solicitacao where id = d.registro_id) y)
           when 'documento' then (select jsonb_build_object('pasta_id', max(pasta_id), 'descricao', string_agg(distinct descricao_informada, ' | '),
                                     'midias', jsonb_agg(jsonb_build_object('id', id, 'midia', midia_externa, 'tipo', tipo_arquivo) order by id))
                                     from recepcao.documento where protocolo = d.protocolo and situacao in ('recebido', 'na_caixa', 'falha'))
           when 'triagem' then (select to_jsonb(y) from (select area_provavel, advogado_pedido, urgencia_declarada, dados
                                     from recepcao.triagem where id = d.registro_id) y)
           when 'pre_agendamento' then (select to_jsonb(p) || jsonb_build_object('protocolo_triagem', t.protocolo, 'area_provavel', t.area_provavel)
                                     from recepcao.pre_agendamento p join recepcao.triagem t on t.id = p.triagem_id where p.id = d.registro_id)
           when 'transferencia' then (select jsonb_build_object('entrada', f.entrada) from recepcao.ferramenta_chamada f where f.id = d.registro_id)
         end as dados,
         (select coalesce(jsonb_agg(jsonb_build_object('de', case when m.direcao = 'recebida' then 'Cliente' else 'Agente' end, 'texto', m.texto)
                   order by m.id), '[]'::jsonb)
            from (select id, direcao, left(conteudo, 400) as texto from recepcao.mensagem
                   where sessao_id = d.sessao_id and conteudo is not null order by id desc limit 14) m) as conversa
    from d join recepcao.sessao s on s.id = d.sessao_id
    left join atom_rec.contato c on c.contato_externo = s.contato_externo
)
select x.*, (select (p.responsaveis)[1] from recepcao.v_pasta p where p.pasta_id = (x.dados ->> 'pasta_id')::bigint) as responsavel_pasta,
       -- Pastas de teste por advogado: as outras pastas ativas do cliente fictício (o da pasta_teste), pelo responsável.
       (select coalesce(jsonb_object_agg(t.r, t.pid), '{}'::jsonb) from (
          select lower(btrim((p.responsaveis)[1])) as r, min(p.pasta_id) as pid from recepcao.v_pasta p
           where p.situacao_pasta = 'ATIVO' and coalesce(btrim((p.responsaveis)[1]), '') <> ''
             and p.pasta_id <> (select (valor #>> '{}')::bigint from atom_rec.config where chave = 'pasta_teste')
             and p.cliente_pessoa_id = (select q.cliente_pessoa_id from recepcao.v_pasta q
                   where q.pasta_id = (select (valor #>> '{}')::bigint from atom_rec.config where chave = 'pasta_teste'))
           group by 1) t) as pastas_teste
  from x order by x.id;"""

PLANEJAR = r"""
// ATOM · Despacho · Planejar (plano 08, E6). Um passo por registro e por ciclo: pessoa -> pasta (prospecção) -> tarefa;
// documento: tarefa -> GED; pré-agendamento: tarefa de confirmação -> (link do advogado) -> compromisso.
// Modo teste: tudo vai para o cliente fictício TESTE ASSISTENTE VIRTUAL e nada de pessoa ou pasta é criado. Se o
// escritório abrir outras pastas ativas desse cliente, uma por advogado (responsável da pasta), a tarefa vai para a
// pasta de teste do advogado que a receberia de verdade, em nome dele; sem pasta para ele, cai na pasta_teste com o
// responsável padrão.
const cfg = $('Enfileirar').first().json.cfg || {};
const teste = cfg.despacho_modo !== 'real';
const PASTA_TESTE = Number(cfg.pasta_teste) || null;
const PADRAO = String(cfg.responsavel_padrao || 'Cristiane Schramm');
const TIPO_PROSPECCAO = cfg.tipo_pasta_prospeccao || null;
const N8N = String(cfg.endereco_n8n || 'https://n8n.hsadv.cloud');
const FERIADOS = new Set(['2026-12-25', '2027-01-01', '2027-02-08', '2027-02-09', '2027-03-26', '2027-04-21', '2027-05-01', '2027-05-27',
  '2027-09-07', '2027-10-12', '2027-11-02', '2027-11-15', '2027-11-20', '2027-12-25']);
const hoje = $now.setZone('America/Sao_Paulo');
function diaUtil(d, pular) {
  let x = pular ? d.plus({ days: 1 }) : d;
  for (let i = 0; i < 20; i++) { if (x.weekday < 6 && !FERIADOS.has(x.toISODate())) return x; x = x.plus({ days: 1 }); }
  return x;
}
// O AutoJur recusa tarefa com a mesma pasta, evento, responsável e prazo ("outro registro com as mesmas informações").
// Cada despacho ganha um horário próprio no dia do prazo, a partir das 8h, tirado do id: duas tarefas do mesmo dia não
// colidem.
const iso = (d, id) => d.set({ hour: 8, minute: 0, second: 0, millisecond: 0 }).plus({ minutes: (Number(id) * 7) % 540 })
  .toISO({ suppressMilliseconds: true });
// O agente usa o nome com tratamento ("Dr. Fulano"); o AutoJur, sem ("Fulano").
const semTitulo = (n) => String(n || '').replace(/^\s*Dr(a)?\.?\s+/i, '').trim();
function fone(t) {
  const s = String(t || '');
  return s.length >= 12 ? '+' + s.slice(0, 2) + ' (' + s.slice(2, 4) + ') ' + s.slice(4, s.length - 4) + '-' + s.slice(-4) : 'não informado';
}
function plano(r) {
  const dd = r.dados || {};
  const proto = r.protocolo || dd.protocolo_triagem || ('REC-' + r.origem + '-' + r.registro_id);
  const cliente = r.perfil === 'cliente' && r.pessoa_id;
  const urg = dd.urgencia_declarada === true;
  const nomeTriagem = dd.dados && (dd.dados.nome || dd.dados.nome_completo);
  const nome = String(r.primeiro_nome || nomeTriagem || 'Contato do WhatsApp ' + String(r.telefone || '').slice(-4));
  let evento = 'ATIVIDADE INTERNA', responsavel = PADRAO, titulo = '', corpo = [], prazo = diaUtil(hoje, !urg);
  let compromisso = false, nova = 'tarefa_criada', vinculo = {};
  if (r.origem === 'solicitacao') {
    evento = 'Enviar/Responder Mensagem'; titulo = 'Pedido do cliente (' + String(dd.tipo || 'outro').replace(/_/g, ' ') + ')';
    corpo.push('Pedido: ' + (dd.descricao || ''));
    if (dd.advogado_mencionado) corpo.push('Advogado mencionado: ' + dd.advogado_mencionado);
    if (dd.solicitante_terceiro) corpo.push('Pedido feito por terceiro: ' + JSON.stringify(dd.solicitante_terceiro));
    if (dd.pasta_id) { vinculo = { pasta_id: Number(dd.pasta_id) }; responsavel = r.responsavel_pasta || PADRAO; }
  } else if (r.origem === 'documento') {
    evento = 'Análise de Documentos'; titulo = 'Documentos recebidos pelo WhatsApp';
    corpo.push('Arquivos: ' + ((dd.midias || []).length) + '. Descrição do cliente: ' + (dd.descricao || 'não informada') + '.');
    corpo.push('Os arquivos estão no GED desta tarefa.');
    if (dd.pasta_id) { vinculo = { pasta_id: Number(dd.pasta_id) }; responsavel = r.responsavel_pasta || PADRAO; }
  } else if (r.origem === 'triagem') {
    titulo = cliente ? 'Novo assunto de cliente' : 'Prospecção: novo contato pelo WhatsApp';
    corpo.push('Área provável: ' + (dd.area_provavel || 'não definida') + (urg ? ' · URGÊNCIA declarada pelo contato' : ''));
    if (dd.advogado_pedido) corpo.push('Advogado pedido: ' + dd.advogado_pedido);
    const dados = dd.dados || {};
    for (const [k, v] of Object.entries(dados)) if (v !== null && v !== '' && typeof v !== 'object') corpo.push(k.replace(/_/g, ' ') + ': ' + String(v).slice(0, 600));
  } else if (r.origem === 'pre_agendamento') {
    const ini = DateTime.fromISO(String(dd.inicio)).setZone('America/Sao_Paulo');
    const quando = ini.toFormat("dd/MM/yyyy 'às' HH'h'mm") + ' (' + (dd.modalidade === 'videoconferencia' ? 'videoconferência' : 'presencial') + (dd.sala ? ', ' + dd.sala : '') + ')';
    responsavel = String(dd.responsavel || PADRAO);
    if (r.situacao === 'confirmado') {
      compromisso = true; nova = 'concluido'; evento = 'Reunião Interna - primeiro atendimento';
      titulo = 'Primeiro atendimento confirmado: ' + quando; prazo = ini;
      corpo.push('Atendimento confirmado pelo advogado e avisado ao contato pelo WhatsApp.');
    } else {
      nova = 'aguardando_confirmacao'; titulo = 'Confirmar pré-agendamento: ' + quando;
      prazo = diaUtil(hoje, false) < ini ? diaUtil(hoje, false) : ini;
      corpo.push('O agente pré-agendou este horário. Confirme ou recuse pelo link (o contato é avisado pelo WhatsApp):');
      corpo.push(N8N + '/webhook/rec-agendamento?t=' + r.link_token);
    }
    corpo.push('Triagem: ' + (dd.protocolo_triagem || '') + ' · Área: ' + (dd.area_provavel || ''));
  } else if (r.origem === 'transferencia') {
    const e = (dd.entrada || {});
    const urgente = e.prioridade === 'urgente';
    titulo = (urgente ? 'URGENTE · ' : '') + 'Conversa passada para a equipe pelo agente';
    if (urgente) prazo = diaUtil(hoje, false);
    corpo.push('Motivo: ' + String(e.motivo || e.resumo || e.razao || JSON.stringify(e)).slice(0, 800));
  }
  if (!vinculo.pasta_id && cliente) vinculo = { pessoa_id: Number(r.pessoa_id) };
  responsavel = semTitulo(responsavel) || PADRAO;
  const pastaDoAdvogado = teste ? Number((r.pastas_teste || {})[responsavel.toLowerCase()]) || null : null;
  const pessoaCriada = r.pessoa_autojur || r.pessoa_do_contato;
  let passo = 'tarefa';
  if (r.origem === 'pre_agendamento' && !['pendente_confirmacao', 'confirmado'].includes(String(dd.situacao)) && r.situacao !== 'confirmado') passo = 'dispensar';
  else if (r.origem === 'documento' && r.tarefa_autojur) passo = 'ged';
  else if (teste) vinculo = { pasta_id: pastaDoAdvogado || PASTA_TESTE };
  else if (!vinculo.pasta_id && !vinculo.pessoa_id) {
    if (!pessoaCriada) passo = 'pessoa';
    else if (r.origem === 'triagem' && TIPO_PROSPECCAO && !r.pasta_autojur) passo = 'pasta';
    else vinculo = r.pasta_autojur ? { pasta_id: Number(String(r.pasta_autojur).split(':')[0]) } : { pessoa_id: Number(String(pessoaCriada).split(':')[0]) };
  }
  const cab = (teste ? (pastaDoAdvogado ? '[TESTE do agente de recepção — pasta de teste de ' + responsavel + '] '
    : '[TESTE do agente de recepção — modo teste, destino real seria ' + responsavel + '] ') : '') +
    '[Recepção Virtual · WhatsApp] ' + titulo + ' · Protocolo ' + proto;
  const conversa = (r.conversa || []).map((m) => m.de + ': ' + String(m.texto || '').replace(/\s+/g, ' ')).join('\n');
  const conteudo = [cab, 'Contato: ' + nome + ' · WhatsApp ' + fone(r.telefone) + ' · ' + (cliente ? 'cliente identificado' : 'novo contato'),
    ...corpo, conversa ? 'Últimas mensagens:\n' + conversa : ''].filter(Boolean).join('\n').slice(0, 7900);
  // Lote próprio por chamada: o AutoJur recusou a 2ª importação no mesmo lote do dia ("outro registro com as mesmas
  // informações").
  const lote = 'rec-' + r.id + '-' + passo + '-' + hoje.toFormat('yyyyMMddHHmmss');
  const base = { despacho_id: r.id, origem: r.origem, registro_id: r.registro_id, protocolo: r.protocolo || '', passo, lote,
    nova_situacao: nova, compromisso, responsavel: teste && !pastaDoAdvogado ? PADRAO : responsavel, tarefa_autojur: r.tarefa_autojur || '',
    conversa_externa: r.conversa_externa, midias: (dd.midias || []), tentativas: Number(r.tentativas) };
  if (passo === 'pessoa') {
    return { ...base, url: '""" + AUTOJUR + r"""/importador/pessoa', corpo: { tipo: 'FISICA', nome: String(nomeTriagem || nome).slice(0, 150),
      categoria: 'Cliente', papel_processual: 'CLIENTE', telefone: String(r.telefone || ''), ativo: true,
      comentario: 'Cadastro criado pelo agente de recepção virtual (WhatsApp), protocolo ' + proto + '.',
      migracao_id: 'rec-pessoa-' + r.contato_externo } };
  }
  if (passo === 'pasta') {
    return { ...base, url: '""" + AUTOJUR + r"""/importador/pasta', corpo: { tipo_pasta: TIPO_PROSPECCAO, ativo: true,
      assunto: ('Prospecção WhatsApp · ' + (dd.area_provavel || '')).slice(0, 200), cliente_principal: String(nomeTriagem || nome).slice(0, 150),
      responsavel_interno: PADRAO, tag: 'Recepção Virtual', observacao: conteudo.slice(0, 3900), migracao_id: 'rec-pasta-' + r.origem + '-' + r.registro_id } };
  }
  const tarefa = { ...vinculo, tipo_evento: 'Providência Interna', evento, responsavel: base.responsavel, situacao: 'NOVA',
    prazo_final: compromisso ? prazo.toISO({ suppressMilliseconds: true }) : iso(prazo, r.id), tag: 'Recepção Virtual', conteudo,
    migracao_id: 'rec-' + r.origem + '-' + r.registro_id + (compromisso ? '-c' : '') };
  if (compromisso) tarefa.local = (r.dados || {}).modalidade === 'videoconferencia' ? 'Videoconferência' : String((r.dados || {}).sala || 'Sala de reuniões');
  return { ...base, url: '""" + AUTOJUR + r"""/importador/tarefa', corpo: tarefa };
}
return $input.all().map((it) => ({ json: plano(it.json) }));"""

RESULTADO_AJ = r"""
// Resposta do importador: { id, uuid }. Repetição do migracao_id volta como recusa e conta como já criado.
return $input.all().map((it, i) => {
  const p = $('Passo').itemMatching(i).json;
  const b = it.json || {};
  const txt = JSON.stringify(b).slice(0, 400);
  const id = b.id != null ? String(b.id) + (b.uuid ? ':' + b.uuid : '') : '';
  const repetido = !id && /migra[cç][aã]o|j[aá] (existe|import|cadastr)|duplic/i.test(txt);
  const ok = !!id || repetido;
  return { json: { ...p, ok, ref: id || (repetido ? 'existente' : ''), erro: ok ? '' : (b.error ? String(b.error.message || b.error) : txt).slice(0, 300) } };
});"""

GRAVAR_PASSO = """
with d as (
  update atom_rec.despacho set
    situacao = case when not $2::boolean then 'falha'
                    when $10 = 'pessoa' then 'pessoa_criada'
                    when $10 = 'pasta' then 'pasta_criada'
                    else $8 end,
    pessoa_autojur = case when $2::boolean and $10 = 'pessoa' then nullif($3, '') else pessoa_autojur end,
    pasta_autojur = case when $2::boolean and $10 = 'pasta' then nullif($3, '') else pasta_autojur end,
    tarefa_autojur = case when $2::boolean and $10 = 'tarefa' and not $11::boolean then nullif($3, '') else tarefa_autojur end,
    compromisso_autojur = case when $2::boolean and $11::boolean then nullif($3, '') else compromisso_autojur end,
    responsavel = coalesce(nullif($9, ''), responsavel),
    tentativas = tentativas + case when $2::boolean then 0 else 1 end,
    erro = case when $2::boolean then null else left($4, 300) end,
    trava_ate = null, atualizado_em = now()
   where id = $1::bigint
  returning tentativas
), s as (
  update recepcao.solicitacao set situacao = case when $2::boolean then 'tarefa_criada' else 'falha' end,
         tarefa_autojur = case when $2::boolean then nullif($3, '') else tarefa_autojur end, atualizada_em = now()
   where $5 = 'solicitacao' and $10 = 'tarefa' and id = $6::bigint and situacao = 'registrada'
     and ($2::boolean or (select tentativas from d) >= 5)
  returning 1
), p as (
  update recepcao.pre_agendamento set tarefa_autojur = nullif($3, ''), atualizada_em = now()
   where $2::boolean and $5 = 'pre_agendamento' and $10 = 'tarefa' and not $11::boolean and id = $6::bigint
  returning 1
), doc as (
  update recepcao.documento set tarefa_autojur = nullif($3, ''), atualizada_em = now()
   where $2::boolean and $5 = 'documento' and $10 = 'tarefa' and protocolo = $7 and situacao in ('recebido', 'na_caixa', 'falha')
  returning 1
)
select (select tentativas from d) as tentativas, (select count(*) from s) + (select count(*) from p) + (select count(*) from doc) as registros;"""

PREPARAR_GED = r"""
// Um item por arquivo. Identificador wa:<id da mensagem na Evolution>. Arquivo de ensaio (id ENSAIO…) vira um PDF
// fictício de uma página, como no REC · Teste · Escrita no AutoJur.
const out = [];
for (const it of $input.all()) {
  const p = it.json;
  const uuid = String(p.tarefa_autojur || '').split(':')[1] || '';
  for (const m of p.midias || []) {
    const chave = String(m.midia || '').replace(/^wa:/, '');
    out.push({ json: { despacho_id: p.despacho_id, doc_id: m.id, chave, ensaio: /^ENSAIO/.test(chave), registro: uuid,
      id_migracao: 'rec-ged-' + m.id, conversa_externa: p.conversa_externa } });
  }
}
return out;"""

ARQUIVO = r"""
// Monta o arquivo binário a partir do base64 da Evolution (ou do PDF fictício do ensaio).
function pdfFicticio(lote) {
  const linhas = ['TESTE DO AGENTE DE RECEPCAO', 'Arquivo ficticio enviado pelo ensaio do canal WhatsApp.', 'Pode ser excluido. ' + lote];
  const texto = 'BT /F1 13 Tf 72 770 Td ' + linhas.map((l, i) => (i ? '0 -20 Td ' : '') + '(' + l + ') Tj').join(' ') + ' ET';
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', '<< /Length ' + texto.length + ' >>\nstream\n' + texto + '\nendstream'];
  let pdf = '%PDF-1.4\n'; const offs = [];
  objs.forEach((o, i) => { offs.push(pdf.length); pdf += (i + 1) + ' 0 obj\n' + o + '\nendobj\n'; });
  const xref = pdf.length;
  pdf += 'xref\n0 ' + (objs.length + 1) + '\n0000000000 65535 f \n' + offs.map((o) => String(o).padStart(10, '0') + ' 00000 n \n').join('');
  pdf += 'trailer\n<< /Size ' + (objs.length + 1) + ' /Root 1 0 R >>\nstartxref\n' + xref + '\n%%EOF\n';
  return Buffer.from(pdf, 'latin1').toString('base64');
}
const EXT = { 'application/pdf': 'pdf', 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'audio/ogg': 'ogg', 'audio/mpeg': 'mp3',
  'application/msword': 'doc', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
  'application/vnd.ms-excel': 'xls', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx' };
return $input.all().map((it, i) => {
  const p = $('Preparar o GED').itemMatching(i).json;
  const r = it.json || {};
  let b64 = r.base64 || null, mime = String(r.mimetype || 'application/octet-stream').split(';')[0], nome = r.fileName || null;
  if (p.ensaio) { b64 = pdfFicticio(p.id_migracao); mime = 'application/pdf'; nome = 'ensaio-' + p.doc_id + '.pdf'; }
  if (!b64) return { json: { ...p, sem_arquivo: true, erro: String((r.response && JSON.stringify(r.response.message)) || r.error || 'arquivo não encontrado na Evolution').slice(0, 200) } };
  nome = nome || ('whatsapp-' + p.doc_id + '.' + (EXT[mime] || 'bin'));
  return { json: { ...p, nome_arquivo: nome }, binary: { data: { data: b64, mimeType: mime, fileName: nome } } };
});"""

RESULTADO_GED = r"""
// Junta o resultado por despacho: só conta como enviado quando todos os arquivos voltaram com uuid do GED.
const por = {};
$input.all().forEach((it, i) => {
  const p = $('Arquivo').itemMatching(i).json;
  const b = it.json || {};
  const uuid = b.uuid ? String(b.uuid) : '';
  const k = String(p.despacho_id);
  por[k] = por[k] || { despacho_id: p.despacho_id, ok: true, ged: [], erro: '', docs_ok: [] };
  if (uuid && !p.sem_arquivo) { por[k].ged.push(uuid); por[k].docs_ok.push({ id: p.doc_id, ged: uuid }); }
  else { por[k].ok = false; por[k].erro = (p.erro || JSON.stringify(b).slice(0, 200)); }
});
return [{ json: { resultados: Object.values(por).map((x) => ({ ...x, ged: x.ged.join(',') })) } }];"""

GRAVAR_GED = """
with r as (
  select * from jsonb_to_recordset($1::jsonb) as x(despacho_id bigint, ok boolean, ged text, erro text, docs_ok jsonb)
), d as (
  update atom_rec.despacho d set situacao = case when r.ok then 'ged_enviado' else 'falha' end,
         ged_autojur = coalesce(nullif(r.ged, ''), d.ged_autojur),
         tentativas = d.tentativas + case when r.ok then 0 else 1 end,
         erro = case when r.ok then null else left(r.erro, 300) end, trava_ate = null, atualizado_em = now()
    from r where d.id = r.despacho_id
  returning d.id
), doc as (
  update recepcao.documento m set situacao = 'enviado_ged', ged_externo = g.ged, atualizada_em = now()
    from (select (e ->> 'id')::bigint as id, e ->> 'ged' as ged from r, jsonb_array_elements(r.docs_ok) e) g
   where m.id = g.id
  returning 1
)
select (select count(*) from d) as despachos, (select count(*) from doc) as documentos;"""


def http_aj(url_expr, corpo_expr, extra_headers=True):
    p = {'method': 'POST', 'url': url_expr, 'authentication': 'genericCredentialType', 'genericAuthType': 'httpCustomAuth',
         'sendBody': True, 'specifyBody': 'json', 'jsonBody': corpo_expr,
         'options': {'timeout': 30000, 'batching': {'batch': {'batchSize': 1, 'batchInterval': 500}},
                     'response': {'response': {'neverError': True}}}}
    if extra_headers:
        p['sendHeaders'] = True
        p['headerParameters'] = {'parameters': [{'name': 'nome_lote', 'value': '={{ $json.lote }}'}]}
    return p


def despacho(ids):
    w = WF('ATOM · REC · Despacho', '## ATOM · REC · Despacho\n\nA cada 5 minutos leva ao AutoJur o que o agente registrou nas '
           'conversas do WhatsApp (wa-…): pedidos, documentos (tarefa + GED), triagens (prospecção), pré-agendamentos '
           '(tarefa com link de confirmação e, confirmado, o compromisso) e transferências. Controle em atom_rec.despacho, '
           'idempotente pelo migracao_id; 5 tentativas. despacho_modo = teste manda tudo para a pasta do cliente fictício. '
           'Gerado por hsadv/n8n/atom/montar_rec.py.')
    w.no('A cada 5 minutos', 'n8n-nodes-base.scheduleTrigger', 1.2,
         {'rule': {'interval': [{'field': 'minutes', 'minutesInterval': 5}]}})
    w.no('Enfileirar', 'n8n-nodes-base.postgres', 2.6, sql(ENFILEIRAR), cred=CRED_PG)
    w.no('Ligado?', 'n8n-nodes-base.if', 2.2,
         se("$json.cfg.despacho_ligado === true && ($json.cfg.despacho_modo === 'real' || Number($json.cfg.pasta_teste) > 0)"))
    w.no('Pegar', 'n8n-nodes-base.postgres', 2.6, sql(PEGAR, "[ String($execution.id) ]"), cred=CRED_PG)
    w.no('Planejar', 'n8n-nodes-base.code', 2, code(PLANEJAR))
    w.no('Passo', 'n8n-nodes-base.switch', 3.2, rotas('$json.passo', ['tarefa', 'pessoa', 'pasta', 'ged', 'dispensar']))
    xr = w.x
    w.no('Importar no AutoJur', 'n8n-nodes-base.httpRequest', 4.2,
         http_aj('={{ $json.url }}', '={{ JSON.stringify($json.corpo) }}'), cred=CRED_AJ, pos=[xr + 240, -200],
         onError='continueRegularOutput')
    w.no('Resultado', 'n8n-nodes-base.code', 2, code(RESULTADO_AJ), pos=[xr + 480, -200])
    w.no('Gravar o passo', 'n8n-nodes-base.postgres', 2.6, sql(GRAVAR_PASSO,
        "[ $json.despacho_id, $json.ok, $json.ref, $json.erro, $json.origem, $json.registro_id, $json.protocolo, "
        "$json.nova_situacao, $json.responsavel, $json.passo, $json.compromisso ]"), cred=CRED_PG, pos=[xr + 720, -200])
    w.no('Preparar o GED', 'n8n-nodes-base.code', 2, code(PREPARAR_GED), pos=[xr + 240, 100])
    w.no('Baixar da Evolution', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'POST', 'url': '={{ "' + EVOLUTION + '/chat/getBase64FromMediaMessage/" + encodeURIComponent($("Enfileirar").first().json.cfg.instancia_evolution || "Hostins Schramm") }}',
        'authentication': 'genericCredentialType', 'genericAuthType': 'httpHeaderAuth', 'sendBody': True, 'specifyBody': 'json',
        'jsonBody': '={{ JSON.stringify({ message: { key: { id: $json.ensaio ? "ensaio" : $json.chave } }, convertToMp4: false }) }}',
        'options': {'timeout': 60000, 'batching': {'batch': {'batchSize': 1, 'batchInterval': 300}},
                    'response': {'response': {'neverError': True}}}}, cred=CRED_EVO, pos=[xr + 480, 100],
        onError='continueRegularOutput')
    w.no('Arquivo', 'n8n-nodes-base.code', 2, code(ARQUIVO), pos=[xr + 720, 100])
    w.no('Enviar ao GED', 'n8n-nodes-base.httpRequest', 4.2, {
        'method': 'POST', 'url': AUTOJUR + '/ged', 'authentication': 'genericCredentialType', 'genericAuthType': 'httpCustomAuth',
        'sendBody': True, 'contentType': 'multipart-form-data',
        'bodyParameters': {'parameters': [
            {'parameterType': 'formBinaryData', 'name': 'arquivo', 'inputDataFieldName': 'data'},
            {'name': 'nome-arquivo', 'value': '={{ $json.nome_arquivo }}'},
            {'name': 'registro', 'value': '={{ $json.registro }}'},
            {'name': 'modulo', 'value': 'TAREFA'},
            {'name': 'tipo-documento', 'value': 'Anexo'},
            {'name': 'id-migracao', 'value': '={{ $json.id_migracao }}'}]},
        'options': {'timeout': 60000, 'batching': {'batch': {'batchSize': 1, 'batchInterval': 500}}}},
        cred=CRED_AJ, pos=[xr + 960, 100], onError='continueRegularOutput')
    w.no('Resultado do GED', 'n8n-nodes-base.code', 2, code(RESULTADO_GED), pos=[xr + 1200, 100])
    w.no('Gravar o GED', 'n8n-nodes-base.postgres', 2.6, sql(GRAVAR_GED, "[ JSON.stringify($json.resultados) ]"),
         cred=CRED_PG, pos=[xr + 1440, 100])
    w.no('Dispensar', 'n8n-nodes-base.postgres', 2.6, sql("""
update atom_rec.despacho set situacao = 'dispensado', trava_ate = null, atualizado_em = now()
 where id = $1::bigint returning id;""", "[ $json.despacho_id ]"), cred=CRED_PG, pos=[xr + 240, 300])
    w.cadeia('A cada 5 minutos', 'Enfileirar', 'Ligado?')
    w.liga('Ligado?', 'Pegar', 0)
    w.cadeia('Pegar', 'Planejar', 'Passo')
    for i in range(3):
        w.liga('Passo', 'Importar no AutoJur', i)
    w.liga('Passo', 'Preparar o GED', 3)
    w.liga('Passo', 'Dispensar', 4)
    w.cadeia('Importar no AutoJur', 'Resultado', 'Gravar o passo')
    w.cadeia('Preparar o GED', 'Baixar da Evolution', 'Arquivo', 'Enviar ao GED', 'Resultado do GED', 'Gravar o GED')
    return w.json(ajustes(ids, 300))


PAGINA = r"""
// Página do link: GET mostra os dados e dois botões; só o POST (botão) muda alguma coisa, para que pré-visualização de
// link em e-mail ou aplicativo não confirme sozinha.
const r = $json;
const esc = (s) => String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
let corpo;
if (!r.encontrado) corpo = '<h1>Link inválido ou já usado</h1><p>Este pré-agendamento não está mais aguardando confirmação.</p>';
else {
  const ini = DateTime.fromISO(String(r.inicio)).setZone('America/Sao_Paulo');
  corpo = '<h1>Pré-agendamento</h1><p><b>' + esc(ini.toFormat("dd/MM/yyyy 'às' HH'h'mm")) + '</b> · ' + esc(r.modalidade === 'videoconferencia' ? 'videoconferência' : 'presencial') +
    '<br>Responsável: ' + esc(r.responsavel) + '<br>Protocolo: ' + esc(r.protocolo) + '</p>' +
    '<form method="POST"><input type="hidden" name="t" value="' + esc(r.token) + '"><button name="a" value="confirmar">Confirmar</button> ' +
    '<button name="a" value="recusar">Recusar</button></form><p>O contato é avisado pelo WhatsApp na hora.</p>';
}
return [{ json: { html: '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pré-agendamento</title>' +
  '<style>body{font-family:system-ui;max-width:520px;margin:40px auto;padding:0 16px}button{font-size:18px;padding:10px 18px;margin-right:8px}</style>' + corpo } }];"""


def agendamento(ids):
    w = WF('ATOM · REC · Agendamento', '## ATOM · REC · Agendamento\n\nLink da tarefa "Confirmar pré-agendamento". GET mostra a '
           'página; POST (botão) confirma ou recusa, muda recepcao.pre_agendamento, avisa o contato pelo WhatsApp e, na '
           'recusa, o número interno. O compromisso na agenda sai no ciclo seguinte do Despacho. Gerado por '
           'hsadv/n8n/atom/montar_rec.py.')
    w.no('Link', 'n8n-nodes-base.webhook', 2, {'multipleMethods': True, 'httpMethod': ['GET', 'POST'], 'path': 'rec-agendamento',
                                               'responseMode': 'responseNode', 'options': {}},
         webhookId='f7a5b6c8-0e1f-4a2b-9c43-5e6f70819203')
    xr = w.x
    w.no('Ler', 'n8n-nodes-base.postgres', 2.6, sql("""
select count(*) > 0 as encontrado, max(to_jsonb(p.inicio) #>> '{}') as inicio, max(p.modalidade) as modalidade, max(p.responsavel) as responsavel,
       max(t.protocolo) as protocolo, $1 as token
  from atom_rec.despacho d
  join recepcao.pre_agendamento p on p.id = d.registro_id
  join recepcao.triagem t on t.id = p.triagem_id
 where d.link_token = $1 and d.origem = 'pre_agendamento' and d.situacao = 'aguardando_confirmacao'
   and p.situacao = 'pendente_confirmacao';""", "[ String($json.query.t || '').replace(/[^0-9a-f]/g, '').slice(0, 64) ]"),
         cred=CRED_PG, pos=[xr + 240, -120])
    w.no('Página', 'n8n-nodes-base.code', 2, code(PAGINA), pos=[xr + 480, -120])
    w.no('Mostrar', 'n8n-nodes-base.respondToWebhook', 1.1, {
        'respondWith': 'text', 'responseBody': '={{ $json.html }}',
        'options': {'responseHeaders': {'entries': [{'name': 'Content-Type', 'value': 'text/html; charset=utf-8'}]}}},
         pos=[xr + 720, -120])
    w.no('Decidir', 'n8n-nodes-base.postgres', 2.6, sql("""
with d as (
  select * from atom_rec.despacho
   where link_token = $1 and origem = 'pre_agendamento' and situacao = 'aguardando_confirmacao' and $2 in ('confirmar', 'recusar')
   for update
), p as (
  update recepcao.pre_agendamento p set situacao = case when $2 = 'confirmar' then 'confirmado' else 'recusado' end, atualizada_em = now()
    from d where p.id = d.registro_id and p.situacao = 'pendente_confirmacao' and p.criada_em >= timestamptz '""" + DESDE + """'
  returning p.id, p.sessao_id, p.inicio, p.modalidade, p.responsavel
), u as (
  update atom_rec.despacho x set situacao = case when $2 = 'confirmar' then 'confirmado' else 'recusado' end,
         cliente_avisado_em = now(), atualizado_em = now()
    from p where x.link_token = $1
  returning x.id
)
select (select count(*) from u) > 0 as feito, $2 as acao, to_jsonb(p.inicio) #>> '{}' as inicio, p.modalidade, p.responsavel, s.conversa_externa,
       s.contato_externo, s.id as sessao_id, c.telefone,
       (select valor #>> '{}' from atom_rec.config where chave = 'numero_alertas') as numero_alertas,
       (select valor #>> '{}' from atom_rec.config where chave = 'instancia_evolution') as instancia
  from p join recepcao.sessao s on s.id = p.sessao_id left join atom_rec.contato c on c.contato_externo = s.contato_externo;""",
        "[ String($json.body.t || '').replace(/[^0-9a-f]/g, '').slice(0, 64), String($json.body.a || '') ]"),
         cred=CRED_PG, pos=[xr + 240, 120], alwaysOutputData=True)
    w.no('Avisos', 'n8n-nodes-base.code', 2, code(r"""
const r = $json;
if (!r.feito) return [{ json: { feito: false, mensagens: [] } }];
const ini = DateTime.fromISO(String(r.inicio)).setZone('America/Sao_Paulo');
const quando = ini.setLocale('pt-BR').toFormat("cccc, dd/MM, 'às' HH'h'mm");
const onde = r.modalidade === 'videoconferencia' ? 'por videoconferência; o link chega por aqui antes do horário' : 'na sede do escritório Hostins Schramm';
const mensagens = [];
if (r.acao === 'confirmar') mensagens.push({ telefone: r.telefone, tipo: 'confirmacao', contato_externo: r.contato_externo, sessao_id: r.sessao_id,
  texto: 'Olá! Seu atendimento está confirmado para ' + quando + ', ' + onde + '. Se precisar remarcar, é só avisar por aqui.' });
else {
  mensagens.push({ telefone: r.telefone, tipo: 'confirmacao', contato_externo: r.contato_externo, sessao_id: r.sessao_id,
    texto: 'Olá! Não conseguimos manter o horário pré-agendado. Nossa equipe vai falar com você por aqui para combinar um novo horário.' });
  if (r.numero_alertas) mensagens.push({ telefone: r.numero_alertas, tipo: 'alerta', contato_externo: 'interno',
    texto: 'ATOM · Recepção: um pré-agendamento foi recusado pelo advogado. Combinar novo horário com o contato.' });
}
return [{ json: { feito: true, acao: r.acao, mensagens, ensaio: String(r.conversa_externa || '').startsWith('teste-'), instancia: r.instancia, partes_maximas: 1 } }];"""),
         pos=[xr + 480, 120])
    w.no('Avisar?', 'n8n-nodes-base.if', 2.2, se('$json.mensagens.length > 0'), pos=[xr + 720, 120])
    w.no('Envio', 'n8n-nodes-base.executeWorkflow', 1.2, chamar(ids.get('envio', 'pendente')), pos=[xr + 960, 60],
         alwaysOutputData=True)
    w.no('Resposta', 'n8n-nodes-base.respondToWebhook', 1.1, {
        'respondWith': 'text',
        'responseBody': "={{ '<!doctype html><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\"><title>Pré-agendamento</title>"
                        "<body style=\"font-family:system-ui;max-width:520px;margin:40px auto;padding:0 16px\"><h1>' + "
                        "($('Avisos').first().json.feito ? ($('Avisos').first().json.acao === 'confirmar' ? 'Confirmado' : 'Recusado') + "
                        "'</h1><p>O contato foi avisado pelo WhatsApp.' : 'Nada mudou</h1><p>Este pré-agendamento não está mais aguardando confirmação.') + '</p>' }}",
        'options': {'responseHeaders': {'entries': [{'name': 'Content-Type', 'value': 'text/html; charset=utf-8'}]}}},
         pos=[xr + 1200, 120])
    w.liga('Link', 'Ler', 0)
    w.liga('Link', 'Decidir', 1)
    w.cadeia('Ler', 'Página', 'Mostrar')
    w.cadeia('Decidir', 'Avisos', 'Avisar?')
    w.liga('Avisar?', 'Envio', 0)
    w.liga('Avisar?', 'Resposta', 1)
    w.liga('Envio', 'Resposta')
    return w.json(ajustes(ids, 60))
