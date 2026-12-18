-- Leitura fixa: quantos clientes conseguem passar pela verificação de identidade. Só contagens.
-- "cliente com pasta ativa" = cliente_pessoa_id de alguma pasta ATIVO em recepcao.v_pasta.
with cli as (
  select p.pessoa_id, p.tipo, p.data_nascimento is not null as nasc, p.cpf_prefixo3 is not null as cpf,
         p.consentimento_ia, p.categoria_cliente, p.ativo,
         exists (select 1 from recepcao.v_telefone t where t.pessoa_id = p.pessoa_id) as fone
    from recepcao.v_pessoa_interna p
   where p.pessoa_id in (select cliente_pessoa_id from recepcao.v_pasta where situacao_pasta = 'ATIVO' and cliente_pessoa_id is not null)
)
select json_build_object(
  'tabela_complementar', (select count(*) from atom_rec.nascimento_complementar),
  'pessoas_com_nascimento_na_visao', (select count(*) from recepcao.v_pessoa_interna where data_nascimento is not null),
  'clientes_com_pasta_ativa', (select count(*) from cli),
  'pessoa_fisica', (select count(*) from cli where tipo = 'FISICA'),
  'pf_com_nascimento', (select count(*) from cli where tipo = 'FISICA' and nasc),
  'pf_com_cpf', (select count(*) from cli where tipo = 'FISICA' and cpf),
  'pf_com_nascimento_e_cpf', (select count(*) from cli where tipo = 'FISICA' and nasc and cpf),
  'pf_com_nascimento_cpf_e_telefone', (select count(*) from cli where tipo = 'FISICA' and nasc and cpf and fone),
  'consentimento', (select json_object_agg(consentimento_ia, n) from (select consentimento_ia, count(*) n from cli group by 1) x),
  'pf_prontos_para_validar', (select count(*) from cli where tipo = 'FISICA' and nasc and cpf and fone and consentimento_ia = 'autorizado')
) as resultado;
