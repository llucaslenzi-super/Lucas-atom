-- Conferência da atom_rec 0008. Só contagens.
select jsonb_build_object(
  'migracao', exists (select 1 from atom_rec.migracao where versao = '0008'),
  'original_guardada', exists (select 1 from atom_rec.visao_original where visao = 'recepcao.v_pasta' and migracao = '0008'),
  'pastas_na_visao', (select count(*) from recepcao.v_pasta),
  'pastas_com_cliente', (select count(*) from recepcao.v_pasta where cliente_pessoa_id is not null),
  'pastas_ativas_com_cliente', (select count(*) from recepcao.v_pasta where cliente_pessoa_id is not null
                                 and (status = 'ATIVO' or situacao_pasta = 'ATIVO')),
  'clientes_distintos', (select count(distinct cliente_pessoa_id) from recepcao.v_pasta),
  'pasta_teste_9068_ligada', (select cliente_pessoa_id is not null from recepcao.v_pasta where pasta_id = 9068),
  'privilegios', (select relacl::text from pg_class where oid = 'recepcao.v_pasta'::regclass),
  'depende_de_atom_rec', exists (select 1 from pg_depend d join pg_rewrite rw on rw.oid = d.objid
                                  join pg_class t on t.oid = d.refobjid join pg_namespace n on n.oid = t.relnamespace
                                 where rw.ev_class = 'recepcao.v_pasta'::regclass and n.nspname = 'atom_rec'),
  'tempo_ms_consulta_por_cliente', (select round(extract(epoch from clock_timestamp() - t0) * 1000)
                                      from (select clock_timestamp() as t0, (select count(*) from recepcao.v_pasta
                                             where cliente_pessoa_id = (select min(cliente_pessoa_id) from recepcao.v_pasta)) as n) z)
) as conferencia;
