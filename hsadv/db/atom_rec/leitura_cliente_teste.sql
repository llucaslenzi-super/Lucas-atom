-- ATOM · Leitura do cadastro do cliente fictício e dos tipos de pasta (plano 08, E6). Só leitura; só códigos e nomes de
-- domínio, nenhum dado de pessoa real.
with c as (select id, nome from sync.consulta)
select jsonb_build_object(
  'pastas_teste', (select coalesce(jsonb_agg(jsonb_build_object('pasta_id', (r.payload ->> 'id')::bigint,
                     'situacao', r.payload ->> 'situacao_pasta', 'tipo_pasta', r.payload ->> 'tipo_pasta')), '[]'::jsonb)
                     from raw.registro r join c on c.id = r.consulta_id
                    where c.nome = 'pastas_integracao_padrao'
                      and upper(coalesce(r.payload ->> 'cliente_principal_nome', '')) like 'TESTE ASSI%'),
  'pessoas_teste', (select coalesce(jsonb_agg(jsonb_build_object('pessoa_id', (r.payload ->> 'id')::bigint,
                     'tem_nascimento', coalesce(r.payload ->> 'data_nascimento', '') <> '')), '[]'::jsonb)
                     from raw.registro r join c on c.id = r.consulta_id
                    where c.nome = 'pessoas_integracao_padrao'
                      and upper(coalesce(r.payload ->> 'nome', '')) like 'TESTE ASSI%'),
  'tipos_pasta', (select coalesce(jsonb_object_agg(t, n), '{}'::jsonb) from (
                    select coalesce(r.payload ->> 'tipo_pasta', '(vazio)') t, count(*) n
                      from raw.registro r join c on c.id = r.consulta_id
                     where c.nome = 'pastas_integracao_padrao' group by 1) x),
  'consultas', (select jsonb_agg(nome order by nome) from c)
) as leitura;
