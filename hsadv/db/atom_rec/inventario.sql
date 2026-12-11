-- ATOM · Inventário do banco do cliente (E1.0 do plano 08)
-- Só leitura e só catálogo: nomes, contagens, tamanhos e configurações. Nenhum dado de pessoa,
-- de conversa ou de processo. Responde uma linha com um jsonb.
with
esq as (
  select n.oid, n.nspname, pg_get_userbyid(n.nspowner) as dono
    from pg_namespace n
   where n.nspname !~ '^pg_' and n.nspname <> 'information_schema'
),
supabase as (
  select unnest(array['auth', 'storage', 'realtime', 'supabase_functions', 'supabase_migrations', 'extensions',
                      'graphql', 'graphql_public', 'pgbouncer', 'vault', 'net', 'cron', 'pgsodium', 'pgsodium_masks', 'pgmq']) as nspname
)
select jsonb_build_object(
  'gerado_em', now(),
  'versao_postgres', current_setting('server_version'),
  'banco', current_database(),
  'usuario_da_conexao', current_user,
  'superusuario', (select rolsuper from pg_roles where rolname = current_user),

  'esquemas', (
    select jsonb_agg(jsonb_build_object(
             'esquema', e.nspname, 'dono', e.dono,
             'do_supabase', e.nspname in (select nspname from supabase),
             'tabelas', (select count(*) from pg_class c where c.relnamespace = e.oid and c.relkind in ('r', 'p')),
             'visoes', (select count(*) from pg_class c where c.relnamespace = e.oid and c.relkind in ('v', 'm')),
             'funcoes', (select count(*) from pg_proc p where p.pronamespace = e.oid),
             'linhas_estimadas', (select coalesce(sum(greatest(c.reltuples, 0)), 0)::bigint from pg_class c where c.relnamespace = e.oid and c.relkind in ('r', 'p')),
             'tamanho_mb', (select round(coalesce(sum(pg_total_relation_size(c.oid)), 0) / 1048576.0, 1) from pg_class c where c.relnamespace = e.oid and c.relkind in ('r', 'p', 'm')))
           order by e.nspname)
      from esq e),

  'tabelas_fora_do_supabase', (
    select jsonb_agg(jsonb_build_object(
             'objeto', n.nspname || '.' || c.relname, 'tipo', c.relkind,
             'linhas_estimadas', greatest(c.reltuples, 0)::bigint,
             'tamanho_mb', round(pg_total_relation_size(c.oid) / 1048576.0, 2),
             'rls', c.relrowsecurity)
           order by n.nspname, c.relname)
      from pg_class c join pg_namespace n on n.oid = c.relnamespace
     where c.relkind in ('r', 'p', 'v', 'm')
       and n.nspname !~ '^pg_' and n.nspname <> 'information_schema'
       and n.nspname not in (select nspname from supabase)),

  'papeis', (
    select jsonb_agg(jsonb_build_object(
             'papel', r.rolname, 'entra', r.rolcanlogin, 'super', r.rolsuper,
             'pertence_a', (select jsonb_agg(g.rolname order by g.rolname) from pg_auth_members m join pg_roles g on g.oid = m.roleid where m.member = r.oid))
           order by r.rolname)
      from pg_roles r
     where r.rolname !~ '^pg_'),

  'extensoes', (select jsonb_agg(jsonb_build_object('nome', x.extname, 'esquema', x.extnamespace::regnamespace::text, 'versao', x.extversion) order by x.extname)
                  from pg_extension x),

  'gatilhos_de_evento', (select coalesce(jsonb_agg(jsonb_build_object('nome', t.evtname, 'evento', t.evtevent, 'ligado', t.evtenabled,
                                                                      'funcao', t.evtfoid::regproc::text, 'tags', t.evttags) order by t.evtname), '[]'::jsonb)
                           from pg_event_trigger t),

  'publicacoes', (select coalesce(jsonb_agg(jsonb_build_object('nome', p.pubname, 'todas_as_tabelas', p.puballtables,
                                                               'tabelas', (select count(*) from pg_publication_tables pt where pt.pubname = p.pubname)) order by p.pubname), '[]'::jsonb)
                    from pg_publication p),

  'privilegios_padrao', (select coalesce(jsonb_agg(jsonb_build_object('papel', pg_get_userbyid(d.defaclrole),
                                                                      'esquema', coalesce(d.defaclnamespace::regnamespace::text, '(todos)'),
                                                                      'tipo', d.defaclobjtype, 'acl', d.defaclacl::text)), '[]'::jsonb)
                           from pg_default_acl d),

  'gatilhos_por_esquema', (select coalesce(jsonb_object_agg(x.esquema, x.qtd), '{}'::jsonb) from (
                             select n.nspname as esquema, count(*) as qtd
                               from pg_trigger t join pg_class c on c.oid = t.tgrelid join pg_namespace n on n.oid = c.relnamespace
                              where not t.tgisinternal group by n.nspname) x),

  'jobs_agendados', case when to_regclass('cron.job') is not null
                         then query_to_xml('select jobid, jobname, schedule, active, database from cron.job order by jobid', false, false, '')::text end,

  'esquemas_expostos_na_api', (select coalesce(jsonb_agg(c), '[]'::jsonb) from pg_roles r, unnest(r.rolconfig) c
                                where r.rolname = 'authenticator' and c like 'pgrst.%'),

  'conexoes', (select coalesce(jsonb_agg(jsonb_build_object('usuario', a.usename, 'aplicacao', a.application_name, 'estado', a.state, 'qtd', a.qtd)), '[]'::jsonb)
                 from (select usename, application_name, state, count(*) as qtd from pg_stat_activity
                        where datname = current_database() group by 1, 2, 3) a),

  'objetos_atom', (select coalesce(jsonb_agg(x.nome), '[]'::jsonb) from (
                     select nspname as nome from pg_namespace where nspname ilike 'atom%'
                     union all select n.nspname || '.' || c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relname ilike 'atom%'
                     union all select rolname from pg_roles where rolname ilike 'atom%') x),

  'migracoes_recepcao', (select jsonb_agg(versao order by versao) from recepcao.migracao)
) as inventario;
