-- ATOM · atom_rec 0003 · Controle do despacho para o AutoJur
-- Versão 0.1, de 11/12/2026. Plano 08, etapas E1 e E6 (itens 32 a 38).
--
-- a) Uma linha por registro do agente que vira algo no AutoJur: solicitação (tarefa), documento
--    (tarefa e GED), triagem (pessoa, pasta e tarefa de prospecção), pré-agendamento (tarefa,
--    links e compromisso) e transferência (tarefa com a ficha).
-- b) Fica ao lado das tabelas de recepcao, ligada pelo id, sem alterar nenhuma delas. Nas tabelas
--    de recepcao a ATOM só grava as colunas que o desenho delas já prevê para isso (situacao,
--    tarefa_autojur, ged_externo), com os valores que elas já aceitam.
-- c) A trava (trava_ate) impede que duas execuções peguem o mesmo registro; a unicidade por origem
--    e registro impede despacho duplo.
-- d) Idempotente; roda numa única transação, pelo workflow ATOM · Banco · Scripts.

select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create table if not exists atom_rec.despacho (
  id bigint generated always as identity primary key,
  origem text not null check (origem in ('solicitacao', 'documento', 'triagem', 'pre_agendamento', 'transferencia')),
  registro_id bigint not null,
  sessao_id bigint not null,
  protocolo text,
  situacao text not null default 'pendente'
    check (situacao in ('pendente', 'pessoa_criada', 'pasta_criada', 'tarefa_criada', 'ged_enviado',
                        'aguardando_confirmacao', 'confirmado', 'recusado', 'concluido', 'dispensado', 'falha')),
  responsavel text,
  pessoa_autojur text,
  pasta_autojur text,
  tarefa_autojur text,
  ged_autojur text,
  compromisso_autojur text,
  link_token text unique default replace(gen_random_uuid()::text, '-', ''),
  cliente_avisado_em timestamptz,
  tentativas smallint not null default 0,
  erro text,
  trava_ate timestamptz,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  unique (origem, registro_id)
);
comment on table atom_rec.despacho is 'ATOM · Controle do envio de cada registro do agente ao AutoJur. registro_id e sessao_id apontam para tabelas de recepcao, sem chave estrangeira.';
create index if not exists despacho_fila on atom_rec.despacho (situacao, origem) where situacao in ('pendente', 'falha', 'pessoa_criada', 'pasta_criada');

-- Pega até p_limite registros de uma origem para despachar, com trava de 5 minutos.
create or replace function atom_rec.despacho_pegar(p_origem text, p_execucao text, p_limite integer default 5)
returns setof atom_rec.despacho language sql volatile security definer set search_path = atom_rec, pg_temp as $f$
  update atom_rec.despacho d
     set trava_ate = now() + interval '5 minutes', atualizado_em = now(),
         erro = case when d.situacao = 'falha' then d.erro else null end
   where d.id in (select x.id from atom_rec.despacho x
                   where x.origem = p_origem
                     and x.situacao in ('pendente', 'falha', 'pessoa_criada', 'pasta_criada')
                     and x.tentativas < 5
                     and (x.trava_ate is null or x.trava_ate < now())
                   order by x.id
                   limit p_limite
                   for update skip locked)
  returning d.*;
$f$;
comment on function atom_rec.despacho_pegar(text, text, integer) is 'ATOM · Separa registros para o despacho, com trava curta, sem que duas execuções peguem o mesmo.';

revoke all on atom_rec.despacho from public;
revoke all on function atom_rec.despacho_pegar(text, text, integer) from public;
grant select, insert, update on atom_rec.despacho to atom_rec_escrita;
grant execute on function atom_rec.despacho_pegar(text, text, integer) to atom_rec_escrita;
do $$
declare papel text;
begin
  foreach papel in array array['anon', 'authenticated', 'service_role'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on atom_rec.despacho from %I', papel);
      execute format('revoke all on function atom_rec.despacho_pegar(text, text, integer) from %I', papel);
    end if;
  end loop;
end
$$;

insert into atom_rec.migracao (versao, descricao)
values ('0003', 'Despacho: controle do envio de tarefas, documentos, prospecção, agendamento e transferência ao AutoJur')
on conflict (versao) do nothing;
