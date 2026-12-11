-- ATOM · atom_rec 0005 · Parâmetros do despacho ao AutoJur
-- Versão 0.1, de 11/12/2026. Plano 08, etapa E6. Só grava em atom_rec.config; lê o espelho uma vez para achar a pasta
-- do cliente fictício TESTE ASSISTENTE VIRTUAL, que recebe todas as tarefas enquanto despacho_modo = teste.
select set_config('lock_timeout', '5s', true), set_config('statement_timeout', '60s', true);

insert into atom_rec.config (chave, valor, descricao) values
  ('despacho_ligado', 'true', 'Liga o envio de tarefas e documentos ao AutoJur.'),
  ('despacho_modo', '"teste"', 'teste: toda tarefa vai para a pasta do cliente fictício e nenhuma pessoa ou pasta é criada no AutoJur. real: destino normal.'),
  ('pasta_teste', coalesce((
     select to_jsonb(min((r.payload ->> 'id')::bigint))
       from raw.registro r join sync.consulta c on c.id = r.consulta_id
      where c.nome = 'pastas_integracao_padrao'
        and upper(coalesce(r.payload ->> 'cliente_principal_nome', '')) like 'TESTE ASSI%'
     having count(*) = 1), 'null'::jsonb),
   'Código da pasta do cliente fictício TESTE ASSISTENTE VIRTUAL, destino de tudo no modo teste.'),
  ('responsavel_padrao', '"Cristiane Schramm"', 'Responsável pelas tarefas sem pasta, das transferências e das prospecções.'),
  ('tipo_pasta_prospeccao', '"Prospecção"', 'Nome do tipo de pasta de prospecção no AutoJur (lido no espelho: 336 pastas). Nulo: a prospecção não cria pasta.'),
  ('endereco_n8n', '"https://n8n.hsadv.cloud"', 'Endereço público do n8n da VPS, usado nos links de confirmação.')
on conflict (chave) do nothing;

insert into atom_rec.migracao (versao, descricao)
values ('0005', 'Parâmetros do despacho ao AutoJur: modo teste com a pasta do cliente fictício')
on conflict (versao) do nothing;
