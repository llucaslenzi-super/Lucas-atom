-- ATOM · Data de nascimento inventada para o cliente fictício TESTE ASSISTENTE VIRTUAL, para o teste da verificação de
-- identidade (T18). Só o cliente fictício; nenhuma pessoa real. Data combinada para o teste: 15/01/1990.
with alvo as (
  select recepcao.num_seguro(r.payload ->> 'id') as pessoa_id
    from raw.registro r join sync.consulta c on c.id = r.consulta_id
   where c.nome = 'pessoas_integracao_padrao' and upper(btrim(coalesce(r.payload ->> 'nome', ''))) like 'TESTE ASSISTENTE VIRTUAL%'
), ins as (
  insert into atom_rec.nascimento_complementar (pessoa_id, data_nascimento, origem)
  select pessoa_id, date '1990-01-15', 'cliente fictício de teste (ATOM)' from alvo where pessoa_id is not null
  on conflict (pessoa_id) do update set data_nascimento = excluded.data_nascimento, origem = excluded.origem, carregado_em = now()
  returning 1
)
select json_build_object('ficticios_gravados', (select count(*) from ins)) as resultado;
