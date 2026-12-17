-- Leitura fixa: a verificação de identidade funciona para o cliente fictício TESTE ASSISTENTE VIRTUAL? (T18)
-- Só o cliente fictício; devolve só verdadeiro/falso e o resultado da função, nunca os dados.
with f as (
  select p.pessoa_id, p.cpf_prefixo3, p.data_nascimento, p.categoria_cliente, p.consentimento_ia, p.tipo
    from recepcao.v_pessoa_interna p
   where p.pessoa_id in (select recepcao.num_seguro(r.payload ->> 'id') from raw.registro r
                           join sync.consulta c on c.id = r.consulta_id
                          where c.nome = 'pessoas_integracao_padrao'
                            and upper(btrim(coalesce(r.payload ->> 'nome', ''))) like 'TESTE ASSISTENTE VIRTUAL%')
)
select coalesce(json_agg(json_build_object(
  'tipo', tipo, 'categoria_cliente', categoria_cliente, 'consentimento_ia', consentimento_ia,
  'tem_cpf', cpf_prefixo3 is not null, 'tem_nascimento', data_nascimento is not null,
  'dados_certos', recepcao.conferir_identidade(pessoa_id, data_nascimento, cpf_prefixo3),
  'data_errada', recepcao.conferir_identidade(pessoa_id, date '1991-02-02', cpf_prefixo3))), '[]'::json) as resultado
from f;
