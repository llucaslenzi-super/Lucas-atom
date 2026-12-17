-- Leitura fixa: tamanho do que a conversa ocupa no banco e movimento do WhatsApp, para estimar a guarda de 6 meses.
-- Só contagens e tamanhos em bytes; nenhum conteúdo.
select json_build_object(
  'tabelas', (select json_agg(json_build_object('tabela', t, 'linhas', n, 'bytes', b) order by b desc) from (
      select c.oid::regclass::text as t, c.reltuples::bigint as n, pg_total_relation_size(c.oid) as b
        from pg_class c join pg_namespace s on s.oid = c.relnamespace
       where c.relkind = 'r' and s.nspname in ('recepcao', 'atom_rec')) x),
  'sessoes', (select count(*) from recepcao.sessao),
  'mensagens', (select count(*) from recepcao.mensagem),
  'bytes_medio_mensagem', (select round(avg(pg_column_size(m.*))) from recepcao.mensagem m),
  'bytes_medio_turno', (select round(avg(pg_column_size(t.*))) from recepcao.turno t),
  'bytes_medio_ferramenta', (select round(avg(pg_column_size(f.*))) from recepcao.ferramenta_chamada f),
  'mensagens_por_sessao', (select round(avg(n), 1) from (select count(*) n from recepcao.mensagem group by sessao_id) x),
  'turnos_por_sessao', (select round(avg(n), 1) from (select count(*) n from recepcao.turno group by sessao_id) x),
  'banco_total_bytes', pg_database_size(current_database()),
  'fora_da_lista_por_dia', (select json_agg(json_build_object('dia', d, 'eventos', n, 'contatos', c) order by d) from (
      select to_char(criado_em at time zone 'America/Sao_Paulo', 'DD/MM') d, count(*) n, count(distinct contato_externo) c
        from atom_rec.evento where tipo = 'fora_da_lista' and criado_em > now() - interval '8 days' group by 1) y)
) as resultado;
