-- ATOM · atom_rec 0008 · Pasta ligada ao cliente (segunda exceção declarada)
-- Versão 0.1, de 14/12/2026. Plano 08c, passo 4, com autorização do Lucas em 14/12.
-- O que muda: SÓ a coluna cliente_pessoa_id de recepcao.v_pasta (visão do Dr. Fábio, migração 0006 dele). Ela passa a
-- usar o cliente_principal_id que a consulta de pastas do AutoJur já envia, quando esse código existe no cadastro de
-- pessoas COM O MESMO NOME. Conferência de 14/12: 1.748 de 1.752 pastas ativas com código batem (id e nome iguais).
-- Garantias:
--   * a definição atual é lida do banco e guardada em atom_rec.visao_original antes de qualquer troca;
--   * a troca é de um único trecho; se o trecho não for encontrado exatamente 1 vez, nada muda (erro);
--   * a visão continua lendo só tabelas do próprio Dr. Fábio (raw, sync): nenhuma dependência de atom_rec;
--   * create or replace mantém nome, colunas, tipos, dono e privilégios; o desfazer recria a definição guardada;
--   * se o Dr. Fábio rodar a 0006 dele de novo, a visão volta ao original sem erro.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

create table if not exists atom_rec.visao_original (
  visao text not null,
  migracao text not null,
  definicao text not null,
  comentario text,
  salva_em timestamptz not null default now(),
  primary key (visao, migracao)
);
comment on table atom_rec.visao_original is 'ATOM · Definição de visões do Dr. Fábio antes de uma exceção declarada da ATOM, para o desfazer.';
revoke all on atom_rec.visao_original from public;

do $$
declare
  atual text := pg_get_viewdef('recepcao.v_pasta'::regclass, true);
  trecho text := 'recepcao.num_seguro(p.payload ->> ''cliente_principal_pessoa_id''::text) AS cliente_pessoa_id';
  novo text := 'COALESCE(recepcao.num_seguro(p.payload ->> ''cliente_principal_pessoa_id''::text), '
            || '( SELECT recepcao.num_seguro(x.payload ->> ''id''::text) FROM raw.registro x '
            || 'WHERE x.consulta_id = (( SELECT cy.id FROM sync.consulta cy WHERE cy.nome = ''pessoas_integracao_padrao''::text)) '
            || 'AND x.chave_natural = (p.payload ->> ''cliente_principal_id''::text) '
            || 'AND upper(btrim(x.payload ->> ''nome''::text)) = upper(btrim(p.payload ->> ''cliente_principal_nome''::text)) '
            || 'LIMIT 1)) AS cliente_pessoa_id';
  vezes int := (length(atual) - length(replace(atual, trecho, ''))) / length(trecho);
begin
  if position('ATOM 0008' in coalesce(obj_description('recepcao.v_pasta'::regclass, 'pg_class'), '')) > 0 then
    raise notice 'v_pasta já tem a 0008; nada a fazer';
    return;
  end if;
  if vezes <> 1 then
    raise exception 'v_pasta mudou: o trecho de cliente_pessoa_id aparece % vezes (esperado 1); nada foi alterado', vezes;
  end if;
  insert into atom_rec.visao_original (visao, migracao, definicao, comentario)
  values ('recepcao.v_pasta', '0008', atual, obj_description('recepcao.v_pasta'::regclass, 'pg_class'))
  on conflict (visao, migracao) do nothing;
  execute 'create or replace view recepcao.v_pasta as ' || replace(atual, trecho, novo);
  execute format('comment on view recepcao.v_pasta is %L',
    coalesce(obj_description('recepcao.v_pasta'::regclass, 'pg_class'), '')
    || ' [ATOM 0008, 14/12/2026: cliente_pessoa_id passa a usar cliente_principal_id quando ele existe no cadastro de '
    || 'pessoas com o mesmo nome. Desfazer: hsadv/db/atom_rec/0008_desfazer.sql.]');
end
$$;

insert into atom_rec.migracao (versao, descricao)
values ('0008', 'Pasta ligada ao cliente: cliente_pessoa_id da v_pasta pelo cliente_principal_id (exceção declarada)')
on conflict (versao) do nothing;
