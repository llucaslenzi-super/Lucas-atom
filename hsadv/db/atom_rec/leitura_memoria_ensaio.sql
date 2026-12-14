-- Leitura: o bloco conversas_anteriores chegou ao modelo nas conversas de ensaio da última hora? Só contagens.
select jsonb_build_object(
  'sessoes_teste_ultima_hora', (select count(*) from recepcao.sessao where conversa_externa like 'teste-wa-%' and criada_em > now() - interval '1 hour'),
  'com_conversas_anteriores', (select count(*) from recepcao.sessao where conversa_externa like 'teste-wa-%' and criada_em > now() - interval '1 hour'
                                  and historico_modelo::text like '%<conversas_anteriores>%'),
  'com_geladeira_no_bloco', (select count(*) from recepcao.sessao where conversa_externa like 'teste-wa-%' and criada_em > now() - interval '1 hour'
                                  and historico_modelo::text like '%<conversas_anteriores>%geladeira%</conversas_anteriores>%'),
  'resposta_do_agente_cita_geladeira', (select count(*) from recepcao.mensagem m join recepcao.sessao s on s.id = m.sessao_id
                                  where s.conversa_externa like 'teste-wa-%' and s.criada_em > now() - interval '1 hour'
                                    and s.historico_modelo::text like '%<conversas_anteriores>%'
                                    and m.direcao = 'enviada' and m.conteudo ilike '%geladeira%')
) as memoria;
