-- ATOM · atom_rec 0004 · Data de nascimento complementar
-- Versão 0.1, de 11/12/2026. Plano 08, etapa E1 (itens 39 e 40). Única exceção à regra de não
-- mexer em objeto de outro esquema; o Dr. Fábio é avisado antes de aplicar.
--
-- a) O AutoJur ainda não envia a data de nascimento ao espelho (Q-36). Até enviar, a data vem de
--    uma tabela fornecida pelo escritório, carregada em atom_rec.nascimento_complementar.
-- b) A tabela só o dono do banco lê, como a própria recepcao.v_pessoa_interna: nenhum papel do agente
--    a alcança. A conferência continua só pela função recepcao.conferir_identidade, que devolve
--    confere ou nao_confere e nunca o valor.
-- c) A visão recepcao.v_pessoa_interna é recriada igual à da migração 0006, com duas linhas de
--    diferença: a data de nascimento passa a ser a do espelho e, na falta dela, a complementar, por um
--    left join. Quando o AutoJur enviar, a do espelho prevalece sozinha. Se a migração 0006 for
--    rodada de novo, a visão volta ao original sem erro. 0004_desfazer.sql faz o mesmo.
-- d) Idempotente; roda numa única transação, pelo workflow ATOM · Banco · Scripts.

select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create table if not exists atom_rec.nascimento_complementar (
  pessoa_id bigint primary key,
  data_nascimento date not null check (data_nascimento > date '1900-01-01'),
  origem text not null,
  carregado_em timestamptz not null default now()
);
comment on table atom_rec.nascimento_complementar is 'ATOM · Data de nascimento fornecida pelo escritório enquanto o espelho do AutoJur não a traz. Só o dono do banco lê.';
revoke all on atom_rec.nascimento_complementar from public;
do $$
declare papel text;
begin
  foreach papel in array array['atom_rec_escrita', 'recepcao_leitura', 'recepcao_escrita', 'recepcao_agente', 'anon', 'authenticated', 'service_role'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on atom_rec.nascimento_complementar from %I', papel);
    end if;
  end loop;
end
$$;

create or replace view recepcao.v_pessoa_interna as
select
  recepcao.num_seguro(r.payload ->> 'id') as pessoa_id,
  r.payload ->> 'tipo' as tipo,
  initcap(split_part(btrim(coalesce(r.payload ->> 'nome', '')), ' ', 1)) as primeiro_nome,
  (r.payload ->> 'situacao') = 'true' as ativo,
  coalesce(r.payload ->> 'categoria_nome', '') ilike '%cliente%' as categoria_cliente,
  coalesce(r.payload ->> 'categoria_nome', '') ilike '%parte contr%' as categoria_parte_contraria,
  case
    when r.payload ->> 'tipo' = 'FISICA'
     and length(regexp_replace(coalesce(r.payload ->> 'cpf_cnpj', ''), '\D', '', 'g')) = 11
    then left(regexp_replace(r.payload ->> 'cpf_cnpj', '\D', '', 'g'), 3)
  end as cpf_prefixo3,
  coalesce(recepcao.data_segura(r.payload ->> 'data_nascimento'), nc.data_nascimento) as data_nascimento,
  case
    when coalesce(r.payload ->> 'tags_controle', '') ilike '%Agente IA Recusado%' then 'recusado'
    when coalesce(r.payload ->> 'tags_controle', '') ilike '%Agente IA Autorizado%' then 'autorizado'
    else 'sem_termo'
  end as consentimento_ia,
  (select array_agg(btrim(m[1]))
     from regexp_matches(coalesce(r.payload ->> 'tags_controle', ''), '([^()]+)\(Responsável cliente\)', 'g') as m
  ) as responsavel_cliente,
  r.atualizado_em as espelho_atualizado_em,
  nullif(r.payload ->> 'uuid', '') as uuid
from raw.registro r
join sync.consulta c on c.id = r.consulta_id
left join atom_rec.nascimento_complementar nc on nc.pessoa_id = recepcao.num_seguro(r.payload ->> 'id')
where c.nome = 'pessoas_integracao_padrao'
  and not exists (
    select 1 from raw.registro x join sync.consulta cx on cx.id = x.consulta_id
    where cx.nome = 'pessoas_excluidas_integracao_padrao' and x.payload ->> 'id' = r.payload ->> 'id');
comment on view recepcao.v_pessoa_interna is 'Definição completa da pessoa, com os dados de verificação. Não é concedida a nenhum papel; só as funções de identificação e de verificação a leem. ATOM · data de nascimento do espelho do AutoJur e, na falta, de atom_rec.nascimento_complementar (atom_rec 0004).';

insert into atom_rec.migracao (versao, descricao)
values ('0004', 'Data de nascimento complementar na verificação de identidade; recria recepcao.v_pessoa_interna com fallback')
on conflict (versao) do nothing;
