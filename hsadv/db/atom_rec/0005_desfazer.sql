-- Desfaz a atom_rec 0005. Só roda com ordem do Lucas. Não há delete: as chaves voltam a nulo e o despacho desliga.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
update atom_rec.config set valor = 'false', atualizado_em = now() where chave = 'despacho_ligado';
