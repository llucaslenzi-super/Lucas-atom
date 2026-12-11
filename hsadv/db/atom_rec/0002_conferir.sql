-- Conferência da atom_rec 0002. Somente nomes, contagens e privilégios.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0002'),
  'memoria_sessao', to_regclass('atom_rec.memoria_sessao') is not null,
  'ficha_chaves', (select jsonb_agg(k order by k) from jsonb_object_keys(atom_rec.ficha_contato('wa-inexistente')) k),
  'agente_executa_ficha', has_function_privilege('recepcao_agente', 'atom_rec.ficha_contato(text)', 'execute'),
  'agente_apaga_memoria', has_table_privilege('recepcao_agente', 'atom_rec.memoria_sessao', 'delete'),
  'visoes_fora_dependentes', (select count(*) from pg_depend d join pg_rewrite rw on rw.oid = d.objid join pg_class v on v.oid = rw.ev_class
                               where d.classid = 'pg_rewrite'::regclass and v.relnamespace = 'atom_rec'::regnamespace
                                 and d.refobjid in (select oid from pg_class where relnamespace <> 'atom_rec'::regnamespace))
) as conferencia_0002;
