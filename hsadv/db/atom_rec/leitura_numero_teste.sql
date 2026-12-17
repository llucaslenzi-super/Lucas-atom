-- Leitura fixa: o número de teste da ATOM (47) 3150-0486 está ligado a alguma pessoa do AutoJur?
-- Só contagens e se é o cliente fictício TESTE ASSISTENTE VIRTUAL; nenhum dado de pessoa real.
with t as (select distinct t.pessoa_id from recepcao.v_telefone t where t.chave = '4731500486')
select json_build_object(
  'pessoas_com_o_numero', (select count(*) from t),
  'e_o_cliente_ficticio', (select count(*) from t join raw.registro r on recepcao.num_seguro(r.payload ->> 'id') = t.pessoa_id
                           join sync.consulta c on c.id = r.consulta_id and c.nome = 'pessoas_integracao_padrao'
                           where upper(coalesce(r.payload ->> 'nome', '')) like 'TESTE ASSI%'),
  'pastas_ativas_do_ficticio', (select count(*) from recepcao.v_pasta p where p.cliente_pessoa_id in (
                           select recepcao.num_seguro(r.payload ->> 'id') from raw.registro r
                           join sync.consulta c on c.id = r.consulta_id and c.nome = 'pessoas_integracao_padrao'
                           where upper(coalesce(r.payload ->> 'nome', '')) like 'TESTE ASSI%'))
) as resultado;
