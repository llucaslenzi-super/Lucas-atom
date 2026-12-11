-- ATOM · Impressão digital da estrutura do banco (E1.1 e E1.2 do plano 08)
-- Só leitura e só catálogo. Para cada objeto fora de atom_rec, devolve o nome e o md5 da sua
-- definição: colunas, visões, funções, restrições, índices, gatilhos e privilégios. Rodada antes e
-- depois de cada migração da ATOM, a lista tem de sair idêntica, menos as exceções declaradas.
-- Não lê nenhuma linha de dado.
with
esq as (
  select oid, nspname from pg_namespace
   where nspname !~ '^pg_' and nspname not in ('information_schema', 'atom_rec')
),
itens as (
  -- esquemas e seus privilégios
  select e.nspname as esquema, 'esquema ' || e.nspname as item, md5(coalesce(n.nspacl::text, '')) as hash
    from esq e join pg_namespace n on n.oid = e.oid
  union all
  -- tabelas, visões e sequências: tipo e privilégios
  select e.nspname, 'rel ' || c.relname, md5(c.relkind::text || '|' || coalesce(c.relacl::text, '') || '|' || c.relrowsecurity::text)
    from pg_class c join esq e on e.oid = c.relnamespace
   where c.relkind in ('r', 'p', 'v', 'm', 'S', 'f')
  union all
  -- colunas
  select e.nspname, 'col ' || c.relname || '.' || a.attname,
         md5(format_type(a.atttypid, a.atttypmod) || '|' || a.attnotnull::text || '|' || coalesce(pg_get_expr(d.adbin, d.adrelid), '') || '|' || coalesce(a.attacl::text, ''))
    from pg_attribute a
    join pg_class c on c.oid = a.attrelid
    join esq e on e.oid = c.relnamespace
    left join pg_attrdef d on d.adrelid = a.attrelid and d.adnum = a.attnum
   where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'p', 'v', 'm', 'f')
  union all
  -- definição das visões
  select e.nspname, 'visao ' || c.relname, md5(pg_get_viewdef(c.oid))
    from pg_class c join esq e on e.oid = c.relnamespace
   where c.relkind in ('v', 'm')
  union all
  -- funções: assinatura, corpo, segurança e privilégios
  select e.nspname, 'funcao ' || p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')',
         md5(coalesce(p.prosrc, '') || '|' || p.prosecdef::text || '|' || coalesce(array_to_string(p.proconfig, ','), '') || '|' || coalesce(p.proacl::text, ''))
    from pg_proc p join esq e on e.oid = p.pronamespace
  union all
  -- restrições
  select e.nspname, 'restricao ' || c.relname || '.' || k.conname, md5(pg_get_constraintdef(k.oid))
    from pg_constraint k join pg_class c on c.oid = k.conrelid join esq e on e.oid = c.relnamespace
  union all
  -- índices
  select e.nspname, 'indice ' || i.relname, md5(pg_get_indexdef(i.oid))
    from pg_index x join pg_class i on i.oid = x.indexrelid join esq e on e.oid = i.relnamespace
  union all
  -- gatilhos
  select e.nspname, 'gatilho ' || c.relname || '.' || t.tgname, md5(pg_get_triggerdef(t.oid))
    from pg_trigger t join pg_class c on c.oid = t.tgrelid join esq e on e.oid = c.relnamespace
   where not t.tgisinternal
  union all
  -- papéis e a quem pertencem (global)
  select '(papeis)', 'papel ' || r.rolname,
         md5(r.rolcanlogin::text || '|' || r.rolsuper::text || '|' ||
             coalesce((select string_agg(g.rolname, ',' order by g.rolname) from pg_auth_members m join pg_roles g on g.oid = m.roleid where m.member = r.oid), ''))
    from pg_roles r where r.rolname !~ '^pg_'
)
select jsonb_build_object(
  'gerado_em', now(),
  'por_esquema', (select jsonb_object_agg(esquema, jsonb_build_object('itens', qtd, 'md5', h)) from (
                    select esquema, count(*) as qtd, md5(string_agg(item || '=' || hash, E'\n' order by item)) as h
                      from itens group by esquema) s),
  'itens', (select jsonb_object_agg(esquema || ' :: ' || item, hash) from itens
             where esquema in ('raw', 'sync', 'esp', 'briefing', 'recepcao', 'public', '(papeis)'))
) as impressao_digital;
