-- Desfaz a atom_rec 0002. Só roda com ordem do Lucas. Apaga os resumos guardados.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
drop function if exists atom_rec.ficha_contato(text);
drop table if exists atom_rec.memoria_sessao;
delete from atom_rec.migracao where versao = '0002';
