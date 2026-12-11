-- Desfaz a atom_rec 0004: volta recepcao.v_pessoa_interna exatamente à definição da migração 0006
-- e apaga a tabela complementar. Só roda com ordem do Lucas.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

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
  recepcao.data_segura(r.payload ->> 'data_nascimento') as data_nascimento,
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
where c.nome = 'pessoas_integracao_padrao'
  and not exists (
    select 1 from raw.registro x join sync.consulta cx on cx.id = x.consulta_id
    where cx.nome = 'pessoas_excluidas_integracao_padrao' and x.payload ->> 'id' = r.payload ->> 'id');
comment on view recepcao.v_pessoa_interna is 'Definição completa da pessoa, com os dados de verificação. Não é concedida a nenhum papel; só as funções de identificação e de verificação a leem.';

drop table if exists atom_rec.nascimento_complementar;
delete from atom_rec.migracao where versao = '0004';
