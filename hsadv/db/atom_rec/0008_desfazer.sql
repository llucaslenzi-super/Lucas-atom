-- Desfaz a atom_rec 0008: recria recepcao.v_pasta exatamente como estava (definição guardada). Só com ordem do Lucas.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
do $$
declare o record;
begin
  select * into o from atom_rec.visao_original where visao = 'recepcao.v_pasta' and migracao = '0008';
  if not found then raise exception 'definição original da 0008 não encontrada'; end if;
  execute 'create or replace view recepcao.v_pasta as ' || o.definicao;
  execute format('comment on view recepcao.v_pasta is %L', o.comentario);
end
$$;
delete from atom_rec.migracao where versao = '0008';
