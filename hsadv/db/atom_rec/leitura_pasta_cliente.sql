-- ATOM · Leitura · pasta × cliente, v2 (plano 08c, passo 4a). Só contagens e nomes de campo; nenhum nome, CPF ou telefone.
-- Pergunta: o cliente_principal_id que vem na consulta de pastas é o código da pessoa (id em pessoas_integracao_padrao)?
-- Confere pela presença do id e pela igualdade do nome (sem acento, maiúsculas, espaços simples).
with c as (select id, nome from sync.consulta),
pas as (select r.payload as p from raw.registro r join c on c.id = r.consulta_id where c.nome = 'pastas_integracao_padrao'),
ativ as (select p from pas where p ->> 'situacao_pasta' = 'ATIVO' or p ->> 'status' = 'ATIVO'),
pes as (select r.payload as p from raw.registro r join c on c.id = r.consulta_id where c.nome = 'pessoas_integracao_padrao'),
norm as (select 1),
a as (
  select a.p ->> 'id' as pasta, a.p ->> 'cliente_principal_id' as cid,
         upper(regexp_replace(translate(coalesce(a.p ->> 'cliente_principal_nome', ''),
           'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ', 'aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC'), '\s+', ' ', 'g')) as cnome
    from ativ a
),
pj as (
  select p ->> 'id' as pid,
         upper(regexp_replace(translate(coalesce(p ->> 'nome', ''),
           'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ', 'aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC'), '\s+', ' ', 'g')) as pnome
    from pes
)
select jsonb_build_object(
  'pastas_ativas', (select count(*) from a),
  'com_cliente_principal_id', (select count(*) from a where coalesce(cid, '') not in ('', '0', 'null')),
  'id_existe_em_pessoas', (select count(*) from a join pj on pj.pid = a.cid),
  'id_existe_e_nome_igual', (select count(*) from a join pj on pj.pid = a.cid and trim(pj.pnome) = trim(a.cnome)),
  'nome_igual_a_alguma_pessoa', (select count(*) from a where exists (select 1 from pj where trim(pj.pnome) = trim(a.cnome) and a.cnome <> '')),
  'nome_igual_a_uma_unica_pessoa', (select count(*) from a where (select count(*) from pj where trim(pj.pnome) = trim(a.cnome) and a.cnome <> '') = 1),
  'faixa_ids_pasta_cliente', (select jsonb_build_object('min', min(cid::bigint), 'max', max(cid::bigint)) from a where cid ~ '^[0-9]+$'),
  'faixa_ids_pessoas', (select jsonb_build_object('min', min(pid::bigint), 'max', max(pid::bigint), 'total', count(*)) from pj where pid ~ '^[0-9]+$'),
  'campos_pessoa', (select jsonb_agg(distinct k) from (select p from pes limit 500) x, jsonb_object_keys(x.p) k),
  'consultas_com_cliente_e_pessoa', (select jsonb_agg(distinct c.nome) from raw.registro r join c on c.id = r.consulta_id
       where r.payload ? 'pessoa_id' and (r.payload ? 'cliente_id' or r.payload ? 'cliente_principal_id')),
  'pasta_teste_9068', (select jsonb_build_object('tem_cliente_id', coalesce(a.cid, '') <> '',
       'id_em_pessoas', exists (select 1 from pj where pj.pid = a.cid),
       'nome_igual', exists (select 1 from pj where pj.pid = a.cid and trim(pj.pnome) = trim(a.cnome)))
     from a where a.pasta = '9068')
) as pasta_cliente;
