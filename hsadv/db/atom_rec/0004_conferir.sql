-- Conferência da atom_rec 0004. Somente contagens e privilégios; nunca datas.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0004'),
  'tabela', to_regclass('atom_rec.nascimento_complementar') is not null,
  'linhas_complementares', (select count(*) from atom_rec.nascimento_complementar),
  'pessoas', (select count(*) from recepcao.v_pessoa_interna),
  'pessoas_com_nascimento', (select count(*) from recepcao.v_pessoa_interna where data_nascimento is not null),
  'visao_usa_complementar', pg_get_viewdef('recepcao.v_pessoa_interna'::regclass) like '%nascimento_complementar%',
  'agente_le_complementar', has_table_privilege('recepcao_agente', 'atom_rec.nascimento_complementar', 'select'),
  'agente_le_pessoa_interna', has_table_privilege('recepcao_agente', 'recepcao.v_pessoa_interna', 'select'),
  'agente_le_pessoa', has_table_privilege('recepcao_agente', 'recepcao.v_pessoa', 'select'),
  'colunas_v_pessoa_interna', (select jsonb_agg(column_name order by ordinal_position) from information_schema.columns
                               where table_schema = 'recepcao' and table_name = 'v_pessoa_interna')
) as conferencia_0004;
