-- ATOM · Carga das datas de nascimento fornecidas pelo escritório em atom_rec.nascimento_complementar (atom_rec 0004).
-- SQL fixo; os dados entram só como parâmetro, na hora, e não ficam no workflow nem nas execuções (carga sem retenção).
--   $1 = lista JSON de linhas { "linha": n, "pessoa_id": "...", "cpf": "...", "nome": "...", "data": "AAAA-MM-DD" }
--   $2 = origem (texto livre curto, por exemplo "planilha do escritório de 18/12/2026")
-- Regras: casa pelo código da pessoa no AutoJur; sem código, pelo CPF (11 dígitos, um único cadastro com ele). O primeiro
-- nome da planilha tem de bater com o do cadastro, para pegar linha trocada. Linha repetida da mesma pessoa: vale a
-- última. Devolve só contagens e os números das linhas recusadas; nenhum dado de pessoa.
with ent as (
  select (x ->> 'linha')::int as linha,
         nullif(regexp_replace(coalesce(x ->> 'pessoa_id', ''), '\D', '', 'g'), '') as cod,
         nullif(regexp_replace(coalesce(x ->> 'cpf', ''), '\D', '', 'g'), '') as cpf,
         upper(split_part(btrim(coalesce(x ->> 'nome', '')), ' ', 1)) as primeiro,
         recepcao.data_segura(x ->> 'data') as data
    from jsonb_array_elements($1::jsonb) x
), pes as (
  select recepcao.num_seguro(r.payload ->> 'id') as pessoa_id,
         regexp_replace(coalesce(r.payload ->> 'cpf_cnpj', ''), '\D', '', 'g') as cpf,
         upper(split_part(btrim(coalesce(r.payload ->> 'nome', '')), ' ', 1)) as primeiro
    from raw.registro r join sync.consulta c on c.id = r.consulta_id
   where c.nome = 'pessoas_integracao_padrao'
), casa as (
  select e.*,
         case when e.cod is not null and length(e.cod) <= 15 then (select p.pessoa_id from pes p where p.pessoa_id = e.cod::bigint limit 1)
              when length(e.cpf) = 11 then (select min(p.pessoa_id) from pes p where p.cpf = e.cpf having count(*) = 1)
         end as pessoa_id
    from ent e
), av as (
  select c.*, (select p.primeiro from pes p where p.pessoa_id = c.pessoa_id limit 1) as primeiro_cadastro,
         c.data is not null and c.data > date '1900-01-01' and c.data <= current_date as data_ok
    from casa c
), boas as (
  select distinct on (pessoa_id) pessoa_id, data from av
   where pessoa_id is not null and data_ok and (primeiro = '' or primeiro = primeiro_cadastro)
   order by pessoa_id, linha desc
), ins as (
  insert into atom_rec.nascimento_complementar (pessoa_id, data_nascimento, origem)
  select pessoa_id, data, left($2, 120) from boas
  on conflict (pessoa_id) do update set data_nascimento = excluded.data_nascimento, origem = excluded.origem, carregado_em = now()
  returning 1
)
select json_build_object(
  'linhas_recebidas', (select count(*) from ent),
  'gravadas', (select count(*) from ins),
  'sem_cadastro', (select coalesce(json_agg(linha order by linha), '[]'::json) from av where pessoa_id is null),
  'data_invalida', (select coalesce(json_agg(linha order by linha), '[]'::json) from av where pessoa_id is not null and not data_ok),
  'nome_diferente', (select coalesce(json_agg(linha order by linha), '[]'::json) from av
                      where pessoa_id is not null and data_ok and primeiro <> '' and primeiro <> primeiro_cadastro),
  'total_na_tabela', (select count(*) from atom_rec.nascimento_complementar) + (select count(*) from ins)
                     - (select count(*) from boas b where exists (select 1 from atom_rec.nascimento_complementar n where n.pessoa_id = b.pessoa_id))
) as resultado;
