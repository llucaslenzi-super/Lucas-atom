-- Desfaz a atom_rec 0007. Só roda com ordem do Lucas: apaga o livro de auditoria inteiro.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
drop trigger if exists registro_envio on atom_rec.envio;
drop trigger if exists registro_evento on atom_rec.evento;
drop trigger if exists registro_despacho on atom_rec.despacho;
drop trigger if exists registro_numero on atom_rec.numero_liberado;
drop trigger if exists registro_config on atom_rec.config;
drop function if exists atom_rec.reg_envio(), atom_rec.reg_evento(), atom_rec.reg_despacho(), atom_rec.reg_numero(),
  atom_rec.reg_config(), atom_rec.coletar(integer), atom_rec.registrar_workflows(text, jsonb),
  atom_rec.registrar(text, text, text, text, text, bigint, text, text, text, jsonb), atom_rec.teste_imutavel();
drop table if exists atom_rec.registro, atom_rec.registro_marca, atom_rec.workflow_versao;
drop function if exists atom_rec.registro_imutavel(), atom_rec.mascarar(text);
delete from atom_rec.migracao where versao = '0007';
