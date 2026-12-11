-- Conferência da atom_rec 0005. Só marcas e contagens.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0005'),
  'chaves', (select count(*) from atom_rec.config where chave in ('despacho_ligado', 'despacho_modo', 'pasta_teste',
             'responsavel_padrao', 'tipo_pasta_prospeccao', 'endereco_n8n')),
  'modo', (select valor from atom_rec.config where chave = 'despacho_modo'),
  'pasta_teste_achada', (select valor <> 'null'::jsonb from atom_rec.config where chave = 'pasta_teste')
) as conferencia;
