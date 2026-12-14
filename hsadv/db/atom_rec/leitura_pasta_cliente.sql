-- ATOM · Leitura · pasta × cliente (plano 08c, passo 4). Só contagens, rótulos e nomes de campo; nenhum nome, CPF ou
-- telefone. Confere se a consulta de envolvidos das pastas está no espelho e se liga pasta ATIVO à pessoa cliente.
with c as (select id, nome from sync.consulta),
env_c as (select c.id, c.nome from c
           where c.nome ilike '%envolv%' or c.id = 8),
env as (select r.consulta_id, r.payload as p from raw.registro r where r.consulta_id in (select id from env_c)),
pas as (select r.payload as p from raw.registro r join c on c.id = r.consulta_id where c.nome = 'pastas_integracao_padrao'),
ativ as (select p from pas where p ->> 'situacao_pasta' = 'ATIVO'),
pes as (select r.payload as p from raw.registro r join c on c.id = r.consulta_id where c.nome = 'pessoas_integracao_padrao'),
cli as (select e.p ->> 'pasta_id' as pasta, e.p ->> 'pessoa_id' as pessoa from env e
         where upper(coalesce(e.p ->> 'qualificacao', '')) like '%CLIENTE%')
select jsonb_build_object(
  'consultas_envolvidos', (select jsonb_agg(jsonb_build_object('id', ec.id, 'nome', ec.nome, 'ativo', sc.ativo,
       'cadencia_min', sc.cadencia_min, 'ultima_ok', w.ultima_execucao_ok,
       'registros', (select count(*) from raw.registro r where r.consulta_id = ec.id)))
     from env_c ec join sync.consulta sc on sc.id = ec.id left join sync.watermark w on w.consulta_id = ec.id),
  'campos_envolvidos', (select jsonb_agg(distinct k) from (select p from env limit 2000) x, jsonb_object_keys(x.p) k),
  'qualificacoes', (select jsonb_object_agg(coalesce(q, '(nulo)'), n) from
       (select e.p ->> 'qualificacao' as q, count(*) as n from env e group by 1 order by 2 desc limit 15) x),
  'campos_pasta_com_cliente', (select jsonb_agg(distinct k) from (select p from pas limit 2000) x, jsonb_object_keys(x.p) k
                                where k ilike '%cliente%' or k ilike '%pessoa%'),
  'pastas_ativas', (select count(*) from ativ),
  'pastas_ativas_com_cliente_envolvido', (select count(distinct a.p ->> 'id') from ativ a join cli on cli.pasta = a.p ->> 'id'),
  'pastas_ativas_com_mais_de_um_cliente', (select count(*) from (select cli.pasta from cli join ativ a on a.p ->> 'id' = cli.pasta
                                            group by 1 having count(distinct cli.pessoa) > 1) x),
  'clientes_envolvidos_que_existem_em_pessoas', (select count(distinct cli.pessoa) from cli
                                                 where cli.pessoa in (select p ->> 'id' from pes)),
  'clientes_envolvidos_distintos', (select count(distinct pessoa) from cli),
  'pasta_teste_9068', jsonb_build_object(
       'na_consulta_de_pastas', exists (select 1 from pas where p ->> 'id' = '9068'),
       'clientes_envolvidos', (select count(*) from cli where pasta = '9068'),
       'tem_numero_cnj', (select coalesce(p ->> 'numero_processo_unificado', p ->> 'numero_processo', '') <> '' from pas where p ->> 'id' = '9068' limit 1)),
  'visao_v_pasta', (select count(*) filter (where cliente_pessoa_id is not null) from recepcao.v_pasta)
) as pasta_cliente;
