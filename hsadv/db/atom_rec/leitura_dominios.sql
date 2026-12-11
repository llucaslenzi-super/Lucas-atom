-- ATOM · Valores de domínio do AutoJur no espelho (plano 08, E6): tipos e nomes de evento de tarefa, categorias e
-- papéis de pessoa, situação de pasta de prospecção. Só leitura; só os 30 valores mais comuns de cada campo de domínio,
-- nunca nome, documento ou contato de pessoa.
with c as (
  select id, nome from sync.consulta
   where nome in ('padrao_tarefas', 'padrao_classificacao_evento', 'pessoas_integracao_padrao', 'pastas_prospeccao')
), kv as (
  select c.nome, e.key, e.value #>> '{}' as v
    from raw.registro r join c on c.id = r.consulta_id, jsonb_each(r.payload) e
   where e.key ~* '(evento|tipo|categoria|papel|situacao|classific|responsavel|tag)'
     and e.key !~* '(nome_pessoa|cpf|cnpj|telefone|email|documento)'
     and jsonb_typeof(e.value) = 'string'
), agg as (
  select nome, key, v, count(*) as n, row_number() over (partition by nome, key order by count(*) desc) as rk
    from kv group by 1, 2, 3
)
select jsonb_object_agg(nome || '.' || key, vals) as dominios
  from (select nome, key, jsonb_agg(jsonb_build_array(v, n) order by n desc) as vals from agg where rk <= 30 group by 1, 2) x;
