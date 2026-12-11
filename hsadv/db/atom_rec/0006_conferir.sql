-- Conferência da atom_rec 0006.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0006'),
  'funcao_nova', (select position('tarefa_criada' in pg_get_functiondef('atom_rec.despacho_pegar(text, text, integer)'::regprocedure)) > 0),
  'escrita_executa', has_function_privilege('atom_rec_escrita', 'atom_rec.despacho_pegar(text, text, integer)', 'execute')
) as conferencia;
