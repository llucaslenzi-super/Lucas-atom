-- Conferência da atom_rec 0003. Somente nomes, contagens e privilégios.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0003'),
  'despacho', to_regclass('atom_rec.despacho') is not null,
  'linhas', (select count(*) from atom_rec.despacho),
  'agente_grava_despacho', has_table_privilege('recepcao_agente', 'atom_rec.despacho', 'update'),
  'agente_apaga_despacho', has_table_privilege('recepcao_agente', 'atom_rec.despacho', 'delete'),
  'agente_executa_pegar', has_function_privilege('recepcao_agente', 'atom_rec.despacho_pegar(text, text, integer)', 'execute')
) as conferencia_0003;
