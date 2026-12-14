-- ATOM · atom_rec 0007 · Registro completo (livro de auditoria)
-- Versão 0.1, de 14/12/2026. Plano 08c, passo 1. Pedido do Lucas: registro de todas as ações de todos (cliente,
-- agente, equipe, ATOM, sistema), sobre qualquer recurso, para auditoria.
-- Regras:
--   * só acrescenta: update, delete e truncate são recusados por gatilho;
--   * detalhe só com ids, números e rótulos; nunca texto de mensagem, CPF, nascimento ou telefone completo;
--   * nada fora de atom_rec; as tabelas do Dr. Fábio (recepcao) são só lidas pela função coletar(), sem gatilho nelas.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create table if not exists atom_rec.registro (
  id bigint generated always as identity primary key,
  em timestamptz not null default now(),
  ator text not null check (ator in ('cliente', 'agente', 'equipe', 'atom', 'sistema', 'rotina')),
  acao text not null,
  recurso text,
  recurso_id text,
  contato_externo text,
  sessao_id bigint,
  workflow text,
  execucao text,
  resultado text not null default 'ok' check (resultado in ('ok', 'falha', 'ensaio')),
  detalhe jsonb not null default '{}'::jsonb,
  origem text not null,
  origem_id bigint,
  unique (origem, origem_id, acao)
);
comment on table atom_rec.registro is 'ATOM · Livro de auditoria: quem fez o quê, em qual recurso, quando e com que resultado. Só acrescenta. Sem texto de mensagem nem dado pessoal.';
create index if not exists registro_em on atom_rec.registro (em);
create index if not exists registro_contato on atom_rec.registro (contato_externo, em);
create index if not exists registro_ator_acao on atom_rec.registro (ator, acao, em);

-- Imutável: qualquer update, delete ou truncate é recusado.
create or replace function atom_rec.registro_imutavel() returns trigger language plpgsql as $f$
begin
  raise exception 'atom_rec.registro só aceita inclusão (ATOM · auditoria)';
end;
$f$;
drop trigger if exists registro_sem_alteracao on atom_rec.registro;
create trigger registro_sem_alteracao before update or delete on atom_rec.registro
  for each row execute function atom_rec.registro_imutavel();
drop trigger if exists registro_sem_truncate on atom_rec.registro;
create trigger registro_sem_truncate before truncate on atom_rec.registro
  for each statement execute function atom_rec.registro_imutavel();

-- Telefone mascarado para o registro: 55 47 9••••-1234.
create or replace function atom_rec.mascarar(p text) returns text language sql immutable as $f$
  select case when coalesce(p, '') = '' then null
              when length(regexp_replace(p, '\D', '', 'g')) < 8 then '••••'
              else left(regexp_replace(p, '\D', '', 'g'), 4) || '••••' || right(regexp_replace(p, '\D', '', 'g'), 4) end;
$f$;

-- Inclusão avulsa, para os workflows (Operação, Agendamento, coletor de workflows).
create or replace function atom_rec.registrar(p_ator text, p_acao text, p_recurso text, p_recurso_id text,
                                              p_contato text, p_sessao bigint, p_workflow text, p_execucao text,
                                              p_resultado text, p_detalhe jsonb)
returns bigint language sql volatile security definer set search_path = atom_rec, pg_temp as $f$
  insert into atom_rec.registro (ator, acao, recurso, recurso_id, contato_externo, sessao_id, workflow, execucao,
                                 resultado, detalhe, origem)
  values (p_ator, p_acao, p_recurso, p_recurso_id, p_contato, p_sessao, p_workflow, p_execucao,
          coalesce(p_resultado, 'ok'), coalesce(p_detalhe, '{}'::jsonb), 'workflow')
  returning id;
$f$;

-- Gatilho: atom_rec.envio -> mensagem enviada / alerta.
create or replace function atom_rec.reg_envio() returns trigger language plpgsql security definer
set search_path = atom_rec, pg_temp as $f$
begin
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  values (new.criado_em,
          case when new.tipo = 'alerta' then 'sistema' else 'agente' end,
          case when new.tipo = 'alerta' then 'alerta_enviado' else 'mensagem_enviada' end,
          'whatsapp', new.mensagem_evolution, new.contato_externo, new.sessao_id,
          case new.situacao when 'enviado' then 'ok' when 'ensaio' then 'ensaio' else 'falha' end,
          jsonb_strip_nulls(jsonb_build_object('tipo', new.tipo, 'parte', new.parte, 'tentativas', new.tentativas,
                             'turno_id', new.turno_id, 'erro', left(new.erro, 120))),
          'envio', new.id)
  on conflict do nothing;
  return new;
end;
$f$;
drop trigger if exists registro_envio on atom_rec.envio;
create trigger registro_envio after insert on atom_rec.envio for each row execute function atom_rec.reg_envio();

-- Gatilho: atom_rec.evento. Conexão vinda do webhook (repetida a cada poucos segundos na queda) não entra;
-- a mudança de estado vem da consulta do workflow Conexão.
create or replace function atom_rec.reg_evento() returns trigger language plpgsql security definer
set search_path = atom_rec, pg_temp as $f$
begin
  if new.tipo = 'conexao' and coalesce(new.detalhe ->> 'origem', '') <> 'consulta' then
    return new;
  end if;
  insert into atom_rec.registro (em, ator, acao, recurso, contato_externo, sessao_id, workflow, execucao, resultado, detalhe, origem, origem_id)
  values (new.criado_em,
          case when new.tipo in ('humano_assumiu', 'comando') then 'equipe'
               when new.tipo in ('descartada', 'fora_da_lista', 'duplicada', 'audio', 'arquivo_recusado') then 'cliente'
               else 'sistema' end,
          new.tipo,
          case when new.tipo in ('conexao') then 'whatsapp' when new.tipo = 'erro' then 'workflow' else 'conversa' end,
          new.contato_externo, new.sessao_id,
          new.detalhe ->> 'workflow', new.detalhe ->> 'execucao',
          case when (new.detalhe ->> 'ensaio') = 'true' then 'ensaio' when new.tipo = 'erro' then 'falha' else 'ok' end,
          new.detalhe - 'ensaio',
          'evento', new.id)
  on conflict do nothing;
  return new;
end;
$f$;
drop trigger if exists registro_evento on atom_rec.evento;
create trigger registro_evento after insert on atom_rec.evento for each row execute function atom_rec.reg_evento();

-- Gatilho: atom_rec.despacho -> cada mudança de situação (o que foi criado no AutoJur, com o id).
create or replace function atom_rec.reg_despacho() returns trigger language plpgsql security definer
set search_path = atom_rec, pg_temp as $f$
declare
  v_contato text;
  v_teste boolean;
begin
  if tg_op = 'UPDATE' and new.situacao is not distinct from old.situacao
     and new.tarefa_autojur is not distinct from old.tarefa_autojur
     and new.ged_autojur is not distinct from old.ged_autojur
     and new.compromisso_autojur is not distinct from old.compromisso_autojur then
    return new;
  end if;
  select s.contato_externo, s.conversa_externa like 'teste-%' into v_contato, v_teste
    from recepcao.sessao s where s.id = new.sessao_id;
  insert into atom_rec.registro (ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  values (case when new.situacao in ('confirmado', 'recusado') then 'equipe' else 'sistema' end,
          'despacho_' || new.situacao,
          'autojur',
          coalesce(new.compromisso_autojur, new.ged_autojur, new.tarefa_autojur, new.pasta_autojur, new.pessoa_autojur),
          v_contato, new.sessao_id,
          case when new.situacao = 'falha' then 'falha' when v_teste then 'ensaio' else 'ok' end,
          jsonb_strip_nulls(jsonb_build_object('origem', new.origem, 'registro_id', new.registro_id, 'protocolo', new.protocolo,
            'pessoa', new.pessoa_autojur, 'pasta', new.pasta_autojur, 'tarefa', new.tarefa_autojur, 'ged', new.ged_autojur,
            'compromisso', new.compromisso_autojur, 'responsavel', new.responsavel, 'tentativas', new.tentativas,
            'erro', left(new.erro, 120), 'despacho_id', new.id)),
          'despacho', null);
  return new;
end;
$f$;
drop trigger if exists registro_despacho on atom_rec.despacho;
create trigger registro_despacho after insert or update on atom_rec.despacho for each row execute function atom_rec.reg_despacho();

-- Gatilho: números liberados (ATOM).
create or replace function atom_rec.reg_numero() returns trigger language plpgsql security definer
set search_path = atom_rec, pg_temp as $f$
begin
  if tg_op = 'UPDATE' and new.ativo is not distinct from old.ativo then return new; end if;
  insert into atom_rec.registro (ator, acao, recurso, recurso_id, detalhe, origem)
  values ('atom', case when new.ativo then 'numero_liberado' else 'numero_bloqueado' end, 'numero_liberado',
          atom_rec.mascarar(new.telefone), jsonb_build_object('rotulo', new.rotulo), 'numero_liberado');
  return new;
end;
$f$;
drop trigger if exists registro_numero on atom_rec.numero_liberado;
create trigger registro_numero after insert or update on atom_rec.numero_liberado for each row execute function atom_rec.reg_numero();

-- Gatilho: configuração alterada (ATOM), com valor antigo e novo; número de alertas mascarado.
create or replace function atom_rec.reg_config() returns trigger language plpgsql security definer
set search_path = atom_rec, pg_temp as $f$
begin
  if tg_op = 'UPDATE' and new.valor is not distinct from old.valor then return new; end if;
  insert into atom_rec.registro (ator, acao, recurso, recurso_id, detalhe, origem)
  values ('atom', 'config_alterada', 'config', new.chave,
          case when new.chave = 'numero_alertas'
               then jsonb_build_object('antes', atom_rec.mascarar(case when tg_op = 'UPDATE' then old.valor #>> '{}' end),
                                       'depois', atom_rec.mascarar(new.valor #>> '{}'))
               else jsonb_build_object('antes', case when tg_op = 'UPDATE' then old.valor end, 'depois', new.valor) end,
          'config');
  return new;
end;
$f$;
drop trigger if exists registro_config on atom_rec.config;
create trigger registro_config after insert or update on atom_rec.config for each row execute function atom_rec.reg_config();

-- Marcas d'água do coletor e fotografia das versões dos workflows.
create table if not exists atom_rec.registro_marca (
  fonte text primary key,
  ultimo_id bigint not null default 0,
  atualizado_em timestamptz not null default now()
);
comment on table atom_rec.registro_marca is 'ATOM · Até onde o coletor do registro já leu cada tabela do agente.';

create table if not exists atom_rec.workflow_versao (
  instancia text not null,
  workflow_id text not null,
  nome text,
  version_id text,
  ativo boolean,
  arquivado boolean,
  atualizado_n8n timestamptz,
  visto_em timestamptz not null default now(),
  primary key (instancia, workflow_id)
);
comment on table atom_rec.workflow_versao is 'ATOM · Última versão vista de cada workflow (VPS e Cloud), para registrar quem mudou o quê.';

-- Começa a ler a partir de agora: o passado já está nas tabelas do agente e na auditoria de 11/12.
insert into atom_rec.registro_marca (fonte, ultimo_id)
select 'mensagem', coalesce(max(id), 0) from recepcao.mensagem
union all select 'turno', coalesce(max(id), 0) from recepcao.turno
union all select 'ferramenta_chamada', coalesce(max(id), 0) from recepcao.ferramenta_chamada
union all select 'triagem', coalesce(max(id), 0) from recepcao.triagem
union all select 'documento', coalesce(max(id), 0) from recepcao.documento
union all select 'pre_agendamento', coalesce(max(id), 0) from recepcao.pre_agendamento
union all select 'solicitacao', coalesce(max(id), 0) from recepcao.solicitacao
on conflict (fonte) do nothing;

-- Coletor: lê o que é novo nas tabelas do agente (só leitura) e acrescenta ao registro. Devolve as contagens.
-- Cada fonte: pega até p_limite ids acima da marca (mx = maior id do lote), grava e avança a marca até mx.
-- Turno: só concluído; a marca para antes do primeiro turno ainda em andamento (até 30 min).
create or replace function atom_rec.coletar(p_limite integer default 2000)
returns jsonb language plpgsql volatile security definer set search_path = atom_rec, pg_temp as $f$
declare
  v jsonb := '{}'::jsonb;
  n integer;
  m bigint;
  mx bigint;
begin
  -- mensagens recebidas (cliente) e gravadas como resposta (agente); só marca de mídia e tamanho, sem conteúdo
  select ultimo_id into m from atom_rec.registro_marca where fonte = 'mensagem' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.mensagem where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select g.criada_em, case when g.direcao = 'recebida' then 'cliente' else 'agente' end,
         case when g.direcao = 'recebida' then 'mensagem_recebida' else 'resposta_gravada' end,
         'mensagem', g.id::text, s.contato_externo, g.sessao_id,
         case when s.conversa_externa like 'teste-%' then 'ensaio' else 'ok' end,
         jsonb_strip_nulls(jsonb_build_object('origem', g.origem, 'midia', g.midia_externa is not null,
                                              'caracteres', length(g.conteudo), 'turno_id', g.turno_id)),
         'mensagem', g.id
    from recepcao.mensagem g left join recepcao.sessao s on s.id = g.sessao_id
   where g.id > m and g.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'mensagem';
  v := v || jsonb_build_object('mensagem', n);

  -- turnos do agente: resultado, custo, tokens
  select ultimo_id into m from atom_rec.registro_marca where fonte = 'turno' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.turno where id > m order by id limit p_limite) z;
  select coalesce(min(id) - 1, mx) into mx from recepcao.turno
   where id > m and id <= mx and concluido_em is null and iniciado_em > now() - interval '30 minutes';
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, execucao, resultado, detalhe, origem, origem_id)
  select coalesce(t.concluido_em, t.iniciado_em), 'agente', 'turno_' || coalesce(t.resultado, 'incompleto'), 'modelo', t.modelo,
         s.contato_externo, t.sessao_id, t.execucao,
         case when s.conversa_externa like 'teste-%' or t.ferramentas_simuladas then 'ensaio'
              when t.resultado is null or t.resultado in ('barrado', 'degradado') then 'falha' else 'ok' end,
         jsonb_strip_nulls(jsonb_build_object('custo_brl', t.custo_estimado_brl, 'tokens_entrada', t.tokens_entrada,
           'tokens_cache', t.tokens_cache, 'tokens_saida', t.tokens_saida, 'latencia_ms', t.latencia_ms,
           'chamadas_modelo', t.chamadas_modelo, 'motivos_barrados', t.motivos_barrados)),
         'turno', t.id
    from recepcao.turno t left join recepcao.sessao s on s.id = t.sessao_id
   where t.id > m and t.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'turno';
  v := v || jsonb_build_object('turno', n);

  -- ferramentas chamadas pelo agente
  select ultimo_id into m from atom_rec.registro_marca where fonte = 'ferramenta_chamada' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.ferramenta_chamada where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select f.criada_em, 'agente', 'ferramenta', 'ferramenta', f.nome, s.contato_externo, t.sessao_id,
         case when s.conversa_externa like 'teste-%' or t.ferramentas_simuladas then 'ensaio' when f.sucesso then 'ok' else 'falha' end,
         jsonb_strip_nulls(jsonb_build_object('turno_id', f.turno_id, 'erro', left(f.erro, 120))),
         'ferramenta_chamada', f.id
    from recepcao.ferramenta_chamada f left join recepcao.turno t on t.id = f.turno_id
    left join recepcao.sessao s on s.id = t.sessao_id
   where f.id > m and f.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'ferramenta_chamada';
  v := v || jsonb_build_object('ferramenta', n);

  -- protocolos criados pelo agente
  select ultimo_id into m from atom_rec.registro_marca where fonte = 'triagem' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.triagem where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select r.criada_em, 'agente', 'triagem_registrada', 'triagem', r.protocolo, s.contato_externo, r.sessao_id,
         case when s.conversa_externa like 'teste-%' then 'ensaio' else 'ok' end,
         jsonb_strip_nulls(jsonb_build_object('area', r.area_provavel, 'urgente', r.urgencia_declarada)),
         'triagem', r.id
    from recepcao.triagem r left join recepcao.sessao s on s.id = r.sessao_id
   where r.id > m and r.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'triagem';
  v := v || jsonb_build_object('triagem', n);

  select ultimo_id into m from atom_rec.registro_marca where fonte = 'documento' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.documento where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select r.criada_em, 'agente', 'documento_registrado', 'documento', r.protocolo, s.contato_externo, r.sessao_id,
         case when s.conversa_externa like 'teste-%' then 'ensaio' else 'ok' end,
         jsonb_strip_nulls(jsonb_build_object('tipo_arquivo', r.tipo_arquivo, 'destino_ged', r.destino_ged)),
         'documento', r.id
    from recepcao.documento r left join recepcao.sessao s on s.id = r.sessao_id
   where r.id > m and r.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'documento';
  v := v || jsonb_build_object('documento', n);

  select ultimo_id into m from atom_rec.registro_marca where fonte = 'pre_agendamento' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.pre_agendamento where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select r.criada_em, 'agente', 'pre_agendamento', 'pre_agendamento', r.id::text, s.contato_externo, r.sessao_id,
         case when s.conversa_externa like 'teste-%' then 'ensaio' else 'ok' end,
         jsonb_strip_nulls(jsonb_build_object('responsavel', r.responsavel, 'modalidade', r.modalidade, 'inicio', r.inicio)),
         'pre_agendamento', r.id
    from recepcao.pre_agendamento r left join recepcao.sessao s on s.id = r.sessao_id
   where r.id > m and r.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'pre_agendamento';
  v := v || jsonb_build_object('pre_agendamento', n);

  select ultimo_id into m from atom_rec.registro_marca where fonte = 'solicitacao' for update;
  select coalesce(max(id), m) into mx from (select id from recepcao.solicitacao where id > m order by id limit p_limite) z;
  insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, contato_externo, sessao_id, resultado, detalhe, origem, origem_id)
  select r.criada_em, 'agente', 'solicitacao_registrada', 'solicitacao', r.protocolo, s.contato_externo, r.sessao_id,
         case when s.conversa_externa like 'teste-%' then 'ensaio' else 'ok' end,
         jsonb_build_object('tipo', r.tipo),
         'solicitacao', r.id
    from recepcao.solicitacao r left join recepcao.sessao s on s.id = r.sessao_id
   where r.id > m and r.id <= mx
  on conflict do nothing;
  get diagnostics n = row_count;
  update atom_rec.registro_marca set ultimo_id = mx, atualizado_em = now() where fonte = 'solicitacao';
  v := v || jsonb_build_object('solicitacao', n);

  return v;
end;
$f$;
comment on function atom_rec.coletar(integer) is 'ATOM · Coletor do registro: lê o que é novo nas tabelas do agente (só leitura, sem conteúdo) e acrescenta ao livro de auditoria.';

-- Fotografia dos workflows: recebe a lista da API do n8n e registra cada mudança.
create or replace function atom_rec.registrar_workflows(p_instancia text, p_lista jsonb)
returns jsonb language plpgsql volatile security definer set search_path = atom_rec, pg_temp as $f$
declare
  w jsonb;
  a atom_rec.workflow_versao%rowtype;
  n_novo integer := 0;
  n_mudou integer := 0;
  primeira boolean := not exists (select 1 from atom_rec.workflow_versao where instancia = p_instancia);
begin
  for w in select * from jsonb_array_elements(coalesce(p_lista, '[]'::jsonb)) loop
    select * into a from atom_rec.workflow_versao where instancia = p_instancia and workflow_id = w ->> 'id';
    if not found then
      insert into atom_rec.workflow_versao (instancia, workflow_id, nome, version_id, ativo, arquivado, atualizado_n8n)
      values (p_instancia, w ->> 'id', w ->> 'name', w ->> 'versionId', (w ->> 'active')::boolean,
              coalesce((w ->> 'isArchived')::boolean, false), (w ->> 'updatedAt')::timestamptz);
      if not primeira then
        insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, workflow, detalhe, origem)
        values (coalesce((w ->> 'updatedAt')::timestamptz, now()), 'atom', 'workflow_criado', 'workflow', w ->> 'id', w ->> 'name',
                jsonb_build_object('instancia', p_instancia, 'ativo', (w ->> 'active')::boolean), 'workflow');
      end if;
      n_novo := n_novo + 1;
    elsif a.version_id is distinct from w ->> 'versionId' or a.ativo is distinct from (w ->> 'active')::boolean
          or a.nome is distinct from w ->> 'name'
          or a.arquivado is distinct from coalesce((w ->> 'isArchived')::boolean, false) then
      insert into atom_rec.registro (em, ator, acao, recurso, recurso_id, workflow, detalhe, origem)
      values (coalesce((w ->> 'updatedAt')::timestamptz, now()), 'atom',
              case when a.ativo is distinct from (w ->> 'active')::boolean
                   then case when (w ->> 'active')::boolean then 'workflow_ativado' else 'workflow_desativado' end
                   when a.arquivado is distinct from coalesce((w ->> 'isArchived')::boolean, false) then 'workflow_arquivado'
                   else 'workflow_alterado' end,
              'workflow', w ->> 'id', w ->> 'name',
              jsonb_strip_nulls(jsonb_build_object('instancia', p_instancia, 'nome_antes', nullif(a.nome, w ->> 'name'),
                'versao_antes', a.version_id, 'versao_depois', w ->> 'versionId')), 'workflow');
      update atom_rec.workflow_versao
         set nome = w ->> 'name', version_id = w ->> 'versionId', ativo = (w ->> 'active')::boolean,
             arquivado = coalesce((w ->> 'isArchived')::boolean, false), atualizado_n8n = (w ->> 'updatedAt')::timestamptz,
             visto_em = now()
       where instancia = p_instancia and workflow_id = w ->> 'id';
      n_mudou := n_mudou + 1;
    end if;
  end loop;
  return jsonb_build_object('instancia', p_instancia, 'novos', n_novo, 'mudaram', n_mudou, 'primeira_leitura', primeira);
end;
$f$;

-- Teste de imutabilidade para a conferência: grava uma linha de teste (legítima no livro) e tenta alterá-la e apagá-la.
create or replace function atom_rec.teste_imutavel() returns boolean language plpgsql volatile security definer
set search_path = atom_rec, pg_temp as $f$
declare
  v_id bigint;
  barrou_update boolean := false;
  barrou_delete boolean := false;
begin
  v_id := atom_rec.registrar('sistema', 'teste_imutavel', 'registro', null, null, null, 'conferencia 0007', null, 'ok', '{}'::jsonb);
  begin
    update atom_rec.registro set acao = 'alterado' where id = v_id;
  exception when others then barrou_update := true;
  end;
  begin
    delete from atom_rec.registro where id = v_id;
  exception when others then barrou_delete := true;
  end;
  return barrou_update and barrou_delete;
end;
$f$;

-- Privilégios: leitura do registro e uso das funções; nenhuma escrita direta na tabela.
revoke all on atom_rec.registro, atom_rec.registro_marca, atom_rec.workflow_versao from public;
grant select on atom_rec.registro, atom_rec.registro_marca, atom_rec.workflow_versao to atom_rec_escrita;
revoke all on function atom_rec.registrar(text, text, text, text, text, bigint, text, text, text, jsonb),
                       atom_rec.coletar(integer), atom_rec.registrar_workflows(text, jsonb), atom_rec.mascarar(text) from public;
grant execute on function atom_rec.registrar(text, text, text, text, text, bigint, text, text, text, jsonb),
                          atom_rec.coletar(integer), atom_rec.registrar_workflows(text, jsonb), atom_rec.mascarar(text)
  to atom_rec_escrita;
do $$
declare papel text;
begin
  foreach papel in array array['anon', 'authenticated', 'service_role'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on all tables in schema atom_rec from %I', papel);
      execute format('revoke all on all sequences in schema atom_rec from %I', papel);
      execute format('revoke all on all functions in schema atom_rec from %I', papel);
    end if;
  end loop;
end
$$;

insert into atom_rec.migracao (versao, descricao)
values ('0007', 'Registro completo (livro de auditoria), gatilhos e coletor')
on conflict (versao) do nothing;
