-- Conferência da atom_rec 0001. Somente nomes, contagens e privilégios.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0001'),
  'tabelas', (select jsonb_agg(c.relname order by c.relname) from pg_class c
               where c.relnamespace = 'atom_rec'::regnamespace and c.relkind = 'r'),
  'config', (select count(*) from atom_rec.config),
  'teto', (select valor from atom_rec.config where chave = 'teto_mensal_brl'),
  'agente_e_atom', pg_has_role('recepcao_agente', 'atom_rec_escrita', 'member'),
  'agente_grava_envio', has_table_privilege('recepcao_agente', 'atom_rec.envio', 'insert'),
  'agente_apaga_envio', has_table_privilege('recepcao_agente', 'atom_rec.envio', 'delete'),
  'agente_executa_contato_id', has_function_privilege('recepcao_agente', 'atom_rec.contato_id(text, text, text, text)', 'execute'),
  'service_role_usa_esquema', case when exists (select 1 from pg_roles where rolname = 'service_role')
                                   then has_schema_privilege('service_role', 'atom_rec', 'usage') end,
  'chaves_estrangeiras_para_fora', (select count(*) from pg_constraint k
                                     where k.contype = 'f' and k.connamespace = 'atom_rec'::regnamespace
                                       and k.confrelid::regclass::text not like 'atom_rec.%')
) as conferencia_0001;
