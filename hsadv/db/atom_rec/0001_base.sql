-- ATOM · atom_rec 0001 · Base do canal WhatsApp
-- Versão 0.1, de 11/12/2026. Plano 08, etapa E1 (itens 8, 9, 15, 17, 19 e 48).
--
-- Separação (plano 08, E1):
-- a) Tudo o que a ATOM cria fica no esquema atom_rec, com comentário começando por "ATOM ·" e
--    registro em atom_rec.migracao. Nada é criado, alterado ou apagado nos esquemas raw, sync,
--    esp, briefing e recepcao.
-- b) Nenhuma chave estrangeira aponta para tabela de outro esquema e nenhuma visão lê tabela de
--    outro esquema: as ligações com recepcao são pelo id, sem dependência no catálogo.
-- c) Papel atom_rec_escrita: lê e grava em atom_rec, sem apagar. É dado ao usuário recepcao_agente,
--    que o n8n da VPS já usa. Desfaz com 0001_desfazer.sql.
-- d) Trava curta: se algum objeto estiver travado por outro processo, a migração desiste em 5 s.
-- e) Idempotente; roda numa única transação, pelo workflow ATOM · Banco · Scripts.

select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create schema if not exists atom_rec;
comment on schema atom_rec is 'ATOM · Agente de recepção no WhatsApp (Evolution): configuração, contatos, envios, eventos, memória e despacho. Tudo o que a ATOM criou neste banco está aqui.';

create table if not exists atom_rec.migracao (
  versao text primary key,
  descricao text not null,
  aplicada_em timestamptz not null default now()
);
comment on table atom_rec.migracao is 'ATOM · Migrações aplicadas pela ATOM neste banco.';

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'atom_rec_escrita') then
    create role atom_rec_escrita nologin;
  end if;
end
$$;
comment on role atom_rec_escrita is 'ATOM · Leitura e gravação, sem exclusão, do esquema atom_rec.';

-- Configuração de operação, lida a cada mensagem.
create table if not exists atom_rec.config (
  chave text primary key,
  valor jsonb not null,
  descricao text not null,
  atualizado_em timestamptz not null default now()
);
comment on table atom_rec.config is 'ATOM · Parâmetros de operação do canal WhatsApp. Mudança vale na próxima mensagem.';

insert into atom_rec.config (chave, valor, descricao) values
  ('agente_ligado', 'true', 'Interruptor geral: falso faz o agente não responder ninguém.'),
  ('somente_liberados', 'true', 'Verdadeiro: só responde aos números de atom_rec.numero_liberado.'),
  ('teto_mensal_brl', '50', 'Teto próprio de gasto do mês com o modelo, em reais.'),
  ('alerta_teto_brl', '40', 'Gasto do mês que dispara o alerta de teto próximo.'),
  ('janela_segundos', '10', 'Silêncio esperado depois da última mensagem antes de responder.'),
  ('espera_maxima_segundos', '45', 'Espera total máxima enquanto o cliente está digitando.'),
  ('limite_mensagens_hora', '20', 'Mensagens recebidas de um contato por hora antes de o agente parar e alertar.'),
  ('tamanho_maximo_mb', '16', 'Tamanho máximo de arquivo aceito.'),
  ('tipos_aceitos', '["application/pdf", "image/", "application/msword", "application/vnd.openxmlformats-officedocument", "application/vnd.ms-excel", "audio/"]', 'Prefixos de tipo de arquivo aceitos.'),
  ('partes_maximas', '3', 'Número máximo de mensagens em que uma resposta é quebrada.'),
  ('retomada_ligada', 'false', 'Lembrete único quando o cliente some no meio da triagem. Depende do aval do Dr. Fábio.'),
  ('lembrete_ligado', 'false', 'Lembrete na véspera do atendimento confirmado. Depende do aval do Dr. Fábio.'),
  ('numero_alertas', 'null', 'Número interno que recebe os alertas: só dígitos, com 55 e DDD.'),
  ('instancia_evolution', '"Hostins Schramm"', 'Nome da instância na Evolution API.')
on conflict (chave) do nothing;

-- Lista de números atendidos enquanto somente_liberados for verdadeiro.
create table if not exists atom_rec.numero_liberado (
  telefone text primary key check (telefone ~ '^[0-9]{12,13}$'),
  rotulo text not null,
  ativo boolean not null default true,
  criado_em timestamptz not null default now()
);
comment on table atom_rec.numero_liberado is 'ATOM · Números que o agente atende durante os testes e a abertura gradual. Só dígitos, com 55 e DDD.';

-- Único lugar com o telefone do contato. A sessão do agente recebe só o identificador wa-...
create table if not exists atom_rec.contato (
  contato_externo text primary key,
  telefone text not null unique check (telefone ~ '^[0-9]{10,15}$'),
  jid text,
  lid text,
  nome_perfil text,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
comment on table atom_rec.contato is 'ATOM · Liga o identificador do contato (wa- + 16 caracteres do SHA-256 do número) ao telefone e aos identificadores do WhatsApp.';
create index if not exists contato_lid on atom_rec.contato (lid) where lid is not null;

create or replace function atom_rec.contato_id(p_telefone text, p_jid text default null, p_lid text default null, p_nome text default null)
returns text language plpgsql volatile security definer set search_path = atom_rec, extensions, pg_temp as $f$
declare
  v_tel text := regexp_replace(coalesce(p_telefone, ''), '\D', '', 'g');
  v_id text;
begin
  if v_tel !~ '^[0-9]{10,15}$' then
    return null;
  end if;
  v_id := 'wa-' || left(encode(digest(v_tel, 'sha256'), 'hex'), 16);
  insert into atom_rec.contato (contato_externo, telefone, jid, lid, nome_perfil)
  values (v_id, v_tel, p_jid, p_lid, left(p_nome, 80))
  on conflict (contato_externo) do update
    set jid = coalesce(excluded.jid, contato.jid),
        lid = coalesce(excluded.lid, contato.lid),
        nome_perfil = coalesce(excluded.nome_perfil, contato.nome_perfil),
        atualizado_em = now();
  return v_id;
end
$f$;
comment on function atom_rec.contato_id(text, text, text, text) is 'ATOM · Identificador wa- do contato a partir do telefone; grava o vínculo em atom_rec.contato.';

-- Cada mensagem que a ATOM enviou. fromMe que não está aqui saiu do celular do escritório.
create table if not exists atom_rec.envio (
  id bigint generated always as identity primary key,
  mensagem_evolution text unique,
  sessao_id bigint,
  turno_id bigint,
  contato_externo text not null,
  tipo text not null check (tipo in ('resposta', 'padrao', 'alerta', 'confirmacao', 'retomada', 'lembrete')),
  parte smallint not null default 1,
  conteudo text,
  situacao text not null check (situacao in ('enviado', 'falha', 'ensaio')),
  tentativas smallint not null default 1,
  erro text,
  criado_em timestamptz not null default now()
);
comment on table atom_rec.envio is 'ATOM · Mensagens enviadas pela ATOM pela Evolution. sessao_id e turno_id apontam para recepcao.sessao e recepcao.turno, sem chave estrangeira.';
create index if not exists envio_sessao on atom_rec.envio (sessao_id, criado_em);
create index if not exists envio_contato on atom_rec.envio (contato_externo, criado_em);

-- Descartes, bloqueios, teto, limite, quedas de conexão: só marcas e números.
create table if not exists atom_rec.evento (
  id bigint generated always as identity primary key,
  tipo text not null check (tipo in ('descartada', 'fora_da_lista', 'desligado', 'duplicada', 'humano_assumiu', 'comando',
                                      'limite_hora', 'teto_alerta', 'teto_atingido', 'arquivo_recusado', 'audio',
                                      'conexao', 'erro', 'ensaio')),
  contato_externo text,
  sessao_id bigint,
  detalhe jsonb not null default '{}'::jsonb,
  criado_em timestamptz not null default now()
);
comment on table atom_rec.evento is 'ATOM · Eventos do canal WhatsApp, só com marcas e números.';
create index if not exists evento_tipo on atom_rec.evento (tipo, criado_em);
create index if not exists evento_contato on atom_rec.evento (contato_externo, criado_em);

-- Estado do canal por sessão do agente (recepcao.sessao), sem alterar a tabela dele.
create table if not exists atom_rec.sessao_canal (
  sessao_id bigint primary key,
  contato_externo text not null,
  digitando_ate timestamptz,
  atualizado_em timestamptz not null default now()
);
comment on table atom_rec.sessao_canal is 'ATOM · Estado do canal por sessão do agente (cliente digitando). sessao_id aponta para recepcao.sessao, sem chave estrangeira.';

-- Privilégios: só atom_rec_escrita, sem exclusão; nada para public nem para a API do Supabase.
revoke all on schema atom_rec from public;
revoke all on all tables in schema atom_rec from public;
revoke all on all functions in schema atom_rec from public;
grant usage on schema atom_rec to atom_rec_escrita;
grant select, insert, update on atom_rec.config, atom_rec.numero_liberado, atom_rec.contato,
                                atom_rec.envio, atom_rec.evento, atom_rec.sessao_canal to atom_rec_escrita;
grant select on atom_rec.migracao to atom_rec_escrita;
grant execute on function atom_rec.contato_id(text, text, text, text) to atom_rec_escrita;
do $$
declare papel text;
begin
  foreach papel in array array['anon', 'authenticated', 'service_role'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on schema atom_rec from %I', papel);
      execute format('revoke all on all tables in schema atom_rec from %I', papel);
      execute format('revoke all on all sequences in schema atom_rec from %I', papel);
      execute format('revoke all on all functions in schema atom_rec from %I', papel);
    end if;
  end loop;
  if exists (select 1 from pg_roles where rolname = 'recepcao_agente') then
    grant atom_rec_escrita to recepcao_agente;
  end if;
end
$$;

insert into atom_rec.migracao (versao, descricao)
values ('0001', 'Base do canal WhatsApp: esquema, papel, configuração, números liberados, contato, envios, eventos e estado do canal')
on conflict (versao) do nothing;
