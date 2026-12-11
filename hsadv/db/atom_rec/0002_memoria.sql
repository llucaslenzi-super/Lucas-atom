-- ATOM · atom_rec 0002 · Memória do contato
-- Versão 0.1, de 11/12/2026. Plano 08, etapas E1 e E4 (itens 23, 24 e 26).
--
-- a) atom_rec.memoria_sessao guarda um resumo de 2 a 4 linhas de cada sessão encerrada, escrito
--    pelo workflow ATOM · REC · Memória · Resumo, com a instrução de não incluir CPF, datas,
--    valores nem dados de saúde.
-- b) atom_rec.ficha_contato(contato) devolve a ficha do contato: o que já está protocolado nas
--    tabelas do agente (triagem, pedidos, pré-agendamentos, documentos, transferência) e os
--    últimos resumos. Sem telefone, CPF, data de nascimento ou texto livre de pedido.
-- c) A ficha é função, e não visão, de propósito: função não cria dependência de catálogo, então
--    uma mudança de coluna nas tabelas de recepcao nunca é bloqueada por causa da ATOM.
-- d) Idempotente; roda numa única transação, pelo workflow ATOM · Banco · Scripts.

select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create table if not exists atom_rec.memoria_sessao (
  sessao_id bigint primary key,
  contato_externo text not null,
  resumo text,
  situacao text not null default 'gerado' check (situacao in ('gerado', 'sem_conteudo', 'falha')),
  modelo text,
  custo_estimado_brl numeric(10, 4),
  gerado_em timestamptz not null default now()
);
comment on table atom_rec.memoria_sessao is 'ATOM · Resumo curto de cada sessão encerrada, para a memória entre conversas. sessao_id aponta para recepcao.sessao, sem chave estrangeira.';
create index if not exists memoria_sessao_contato on atom_rec.memoria_sessao (contato_externo, gerado_em desc);

create or replace function atom_rec.ficha_contato(p_contato text)
returns jsonb language sql stable security definer set search_path = atom_rec, recepcao, pg_temp as $f$
  select jsonb_build_object(
    'contato', p_contato,
    'primeiro_nome', (select s.primeiro_nome from recepcao.sessao s
                       where s.contato_externo = p_contato and s.primeiro_nome is not null order by s.id desc limit 1),
    'perfil', (select s.perfil from recepcao.sessao s where s.contato_externo = p_contato order by s.id desc limit 1),
    'conversas', (select count(*) from recepcao.sessao s where s.contato_externo = p_contato),
    'ultima_conversa_em', (select max(s.criada_em) from recepcao.sessao s where s.contato_externo = p_contato),
    'ultima_triagem', (select jsonb_build_object('protocolo', t.protocolo, 'area', t.area_provavel, 'advogado_pedido', t.advogado_pedido, 'em', t.criada_em)
                         from recepcao.triagem t join recepcao.sessao s on s.id = t.sessao_id
                        where s.contato_externo = p_contato order by t.id desc limit 1),
    'pedidos', (select coalesce(jsonb_agg(jsonb_build_object('protocolo', x.protocolo, 'tipo', x.tipo, 'situacao', x.situacao, 'em', x.criada_em) order by x.id desc), '[]'::jsonb)
                  from (select so.id, so.protocolo, so.tipo, so.situacao, so.criada_em
                          from recepcao.solicitacao so join recepcao.sessao s on s.id = so.sessao_id
                         where s.contato_externo = p_contato order by so.id desc limit 5) x),
    'agendamentos', (select coalesce(jsonb_agg(jsonb_build_object('responsavel', x.responsavel, 'inicio', x.inicio, 'modalidade', x.modalidade, 'situacao', x.situacao) order by x.inicio), '[]'::jsonb)
                       from (select p.responsavel, p.inicio, p.modalidade, p.situacao
                               from recepcao.pre_agendamento p join recepcao.sessao s on s.id = p.sessao_id
                              where s.contato_externo = p_contato
                                and p.situacao in ('pendente_confirmacao', 'confirmado') and p.fim > now()) x),
    'documentos_recebidos', (select count(*) from recepcao.documento d join recepcao.sessao s on s.id = d.sessao_id
                              where s.contato_externo = p_contato),
    'ultima_transferencia', (select jsonb_build_object('em', t.iniciado_em, 'motivo', fc.entrada ->> 'motivo')
                               from recepcao.turno t join recepcao.sessao s on s.id = t.sessao_id
                               left join recepcao.ferramenta_chamada fc on fc.turno_id = t.id and fc.nome = 'transferir_para_humano'
                              where s.contato_externo = p_contato and t.resultado = 'transferido'
                              order by t.id desc limit 1),
    'resumos', (select coalesce(jsonb_agg(jsonb_build_object('em', x.gerado_em, 'resumo', x.resumo) order by x.gerado_em desc), '[]'::jsonb)
                  from (select m.gerado_em, m.resumo from atom_rec.memoria_sessao m
                         where m.contato_externo = p_contato and m.situacao = 'gerado'
                         order by m.gerado_em desc limit 3) x)
  );
$f$;
comment on function atom_rec.ficha_contato(text) is 'ATOM · Ficha do contato para a memória entre conversas: só registros protocolados e resumos curtos.';

revoke all on atom_rec.memoria_sessao from public;
revoke all on function atom_rec.ficha_contato(text) from public;
grant select, insert, update on atom_rec.memoria_sessao to atom_rec_escrita;
grant execute on function atom_rec.ficha_contato(text) to atom_rec_escrita;
do $$
declare papel text;
begin
  foreach papel in array array['anon', 'authenticated', 'service_role'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on atom_rec.memoria_sessao from %I', papel);
      execute format('revoke all on function atom_rec.ficha_contato(text) from %I', papel);
    end if;
  end loop;
end
$$;

insert into atom_rec.migracao (versao, descricao)
values ('0002', 'Memória: resumo por sessão e ficha do contato')
on conflict (versao) do nothing;
