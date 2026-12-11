-- Desfaz a atom_rec 0001 e, com ela, todo o esquema atom_rec. Só roda com ordem do Lucas.
-- Antes, desfazer a 0004 (volta a visão recepcao.v_pessoa_interna da migração 0006).
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
do $$
begin
  -- Trava de segurança: o drop ... cascade levaria junto qualquer visão de outro esquema que use
  -- atom_rec (a v_pessoa_interna, depois da 0004). Se houver, para tudo.
  if to_regnamespace('atom_rec') is not null and exists (
       select 1 from pg_depend d
         join pg_rewrite rw on rw.oid = d.objid
         join pg_class v on v.oid = rw.ev_class
        where d.classid = 'pg_rewrite'::regclass
          and d.refobjid in (select oid from pg_class where relnamespace = 'atom_rec'::regnamespace)
          and v.relnamespace <> 'atom_rec'::regnamespace) then
    raise exception 'Há visão fora de atom_rec que usa atom_rec. Rode 0004_desfazer.sql antes.';
  end if;
  if exists (select 1 from pg_roles where rolname = 'atom_rec_escrita') then
    if exists (select 1 from pg_roles where rolname = 'recepcao_agente') then
      revoke atom_rec_escrita from recepcao_agente;
    end if;
  end if;
end
$$;
drop schema if exists atom_rec cascade;
drop role if exists atom_rec_escrita;
