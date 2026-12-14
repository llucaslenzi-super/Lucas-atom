-- Leitura: tempo da v_pasta filtrada por cliente depois da 0008 (sem dados pessoais, só contagens e tempo).
with t0 as (select clock_timestamp() as t),
     q as (select count(*) as n from recepcao.v_pasta
            where cliente_pessoa_id = (select cliente_pessoa_id from recepcao.v_pasta where pasta_id = 9068)),
     t1 as (select clock_timestamp() as t, (select n from q) as n)
select jsonb_build_object(
  'pastas_do_cliente_teste', (select n from t1),
  'ms', (select round(extract(epoch from (select t from t1) - (select t from t0)) * 1000)),
  'pasta_9068_ativa', (select status from recepcao.v_pasta where pasta_id = 9068)
) as tempo;
