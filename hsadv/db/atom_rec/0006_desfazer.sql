-- Desfaz a atom_rec 0006: volta a função da 0003. Só roda com ordem do Lucas.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);
create or replace function atom_rec.despacho_pegar(p_origem text, p_execucao text, p_limite integer default 5)
returns setof atom_rec.despacho language sql volatile security definer set search_path = atom_rec, pg_temp as $f$
  update atom_rec.despacho d
     set trava_ate = now() + interval '5 minutes', atualizado_em = now(),
         erro = case when d.situacao = 'falha' then d.erro else null end
   where d.id in (select x.id from atom_rec.despacho x
                   where x.origem = p_origem
                     and x.situacao in ('pendente', 'falha', 'pessoa_criada', 'pasta_criada')
                     and x.tentativas < 5
                     and (x.trava_ate is null or x.trava_ate < now())
                   order by x.id
                   limit p_limite
                   for update skip locked)
  returning d.*;
$f$;
