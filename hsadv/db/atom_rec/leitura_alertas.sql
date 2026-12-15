-- Leitura fixa: avisos internos (tipo 'alerta') enviados nos últimos 3 dias, em horário de Brasília.
-- Só alertas da própria ATOM para o número interno; nenhuma conversa de cliente.
select coalesce(json_agg(json_build_object(
         'quando', to_char(criado_em at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI'),
         'situacao', situacao, 'texto', left(conteudo, 160)) order by id), '[]'::json) as resultado
from atom_rec.envio
where tipo = 'alerta' and criado_em > now() - interval '3 days';
