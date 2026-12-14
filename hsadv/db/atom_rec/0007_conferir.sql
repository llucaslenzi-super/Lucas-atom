-- Conferência da atom_rec 0007 (registro completo). Só leitura, salvo o teste de imutabilidade, que roda dentro de
-- um bloco que sempre desfaz.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0007'),
  'tabela', to_regclass('atom_rec.registro') is not null,
  'gatilhos', (select jsonb_object_agg(tgname, tgrelid::regclass::text) from pg_trigger
                where not tgisinternal and tgname like 'registro_%'
                  and tgrelid in (select c.oid from pg_class c where c.relnamespace = 'atom_rec'::regnamespace)),
  'marcas', (select jsonb_object_agg(fonte, ultimo_id) from atom_rec.registro_marca),
  'escrita_le', has_table_privilege('atom_rec_escrita', 'atom_rec.registro', 'select'),
  'escrita_nao_insere_direto', not has_table_privilege('atom_rec_escrita', 'atom_rec.registro', 'insert'),
  'escrita_nao_apaga', not has_table_privilege('atom_rec_escrita', 'atom_rec.registro', 'delete'),
  'escrita_coleta', has_function_privilege('atom_rec_escrita', 'atom_rec.coletar(integer)', 'execute'),
  'service_role_nada', not exists (select 1 from pg_roles where rolname = 'service_role')
                       or not has_table_privilege('service_role', 'atom_rec.registro', 'select'),
  'imutavel', (select atom_rec.teste_imutavel())
) as conferencia;
