-- Leitura fixa: quantos compromissos com horário cada advogado tem no AutoJur nos próximos 30 dias
-- (recepcao.v_agenda_ocupada, que o agente usa para não oferecer horário ocupado). Só contagens.
select coalesce(json_agg(json_build_object('responsavel', responsavel, 'compromissos', qtd,
         'primeiro', primeiro, 'ultimo', ultimo) order by qtd desc), '[]'::json) as resultado
from (select responsavel, count(*) qtd,
             to_char(min(inicio) at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI') primeiro,
             to_char(max(inicio) at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI') ultimo
      from recepcao.v_agenda_ocupada
      where inicio < now() + interval '30 days' and fim > now()
      group by responsavel) x;
