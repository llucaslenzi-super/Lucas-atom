-- Leitura fixa: linha do tempo do estado do WhatsApp (só eventos de conexão, sem dados de clientes).
-- Mostra as mudanças registradas pela checagem de 5 em 5 minutos (origem 'consulta') nos últimos 3 dias,
-- em horário de Brasília, e a contagem por hora dos avisos que o próprio WhatsApp mandou (origem 'webhook').
select json_build_object(
  'mudancas', (select coalesce(json_agg(json_build_object(
                  'quando', to_char(criado_em at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI'),
                  'estado', detalhe ->> 'estado', 'anterior', detalhe ->> 'anterior') order by id), '[]'::json)
               from atom_rec.evento
               where tipo = 'conexao' and detalhe ->> 'origem' = 'consulta' and criado_em > now() - interval '3 days'),
  'webhook_por_hora', (select coalesce(json_agg(json_build_object('hora', h, 'estado', e, 'qtd', q) order by h, e), '[]'::json)
               from (select to_char(date_trunc('hour', criado_em at time zone 'America/Sao_Paulo'), 'DD/MM HH24h') h,
                            detalhe ->> 'estado' e, count(*) q
                     from atom_rec.evento
                     where tipo = 'conexao' and detalhe ->> 'origem' = 'webhook' and criado_em > now() - interval '3 days'
                     group by 1, 2) x)
) as resultado;
