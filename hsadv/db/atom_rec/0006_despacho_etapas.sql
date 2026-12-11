-- ATOM · atom_rec 0006 · Etapas seguintes do despacho
-- Versão 0.1, de 11/12/2026. Plano 08, etapa E6. Só troca a função atom_rec.despacho_pegar: passa a separar também o
-- documento com tarefa já criada (falta o envio ao GED) e o pré-agendamento confirmado pelo advogado (falta o
-- compromisso na agenda). Nada fora de atom_rec.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create or replace function atom_rec.despacho_pegar(p_origem text, p_execucao text, p_limite integer default 5)
returns setof atom_rec.despacho language sql volatile security definer set search_path = atom_rec, pg_temp as $f$
  update atom_rec.despacho d
     set trava_ate = now() + interval '5 minutes', atualizado_em = now(),
         erro = case when d.situacao = 'falha' then d.erro else null end
   where d.id in (select x.id from atom_rec.despacho x
                   where x.origem = p_origem
                     and (x.situacao in ('pendente', 'falha', 'pessoa_criada', 'pasta_criada')
                          or (x.origem = 'documento' and x.situacao = 'tarefa_criada')
                          or (x.origem = 'pre_agendamento' and x.situacao = 'confirmado'))
                     and x.tentativas < 5
                     and (x.trava_ate is null or x.trava_ate < now())
                   order by x.id
                   limit p_limite
                   for update skip locked)
  returning d.*;
$f$;
comment on function atom_rec.despacho_pegar(text, text, integer) is 'ATOM · Separa registros para o despacho, com trava curta, sem que duas execuções peguem o mesmo. Inclui o documento à espera do GED e o pré-agendamento confirmado.';

insert into atom_rec.migracao (versao, descricao)
values ('0006', 'Despacho: etapas do GED e do compromisso confirmado')
on conflict (versao) do nothing;
