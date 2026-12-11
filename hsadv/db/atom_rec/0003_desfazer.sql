-- Desfaz a atom_rec 0003. Só roda com ordem do Lucas. Perde o controle do que já foi despachado.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
drop function if exists atom_rec.despacho_pegar(text, text, integer);
drop table if exists atom_rec.despacho;
delete from atom_rec.migracao where versao = '0003';
