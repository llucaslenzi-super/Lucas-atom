# Plano — fechar o fluxo de atendimento do HSADV (o que existe × o que falta construir)

## Contexto

O Lucas corrigiu o fluxograma de atendimento (v2, em `hsadv/docs/fluxo/`) e pediu: analisar o fluxo, analisar todos os workflows das duas instâncias n8n, dizer o que já temos e o que precisa ser criado, e planejar a construção.

Decisões já dadas pelo Lucas nesta conversa:
- A ATOM executa direto nos n8n, pelas APIs.
- O agente **cria pessoa e pasta de prospecção** no AutoJur (não só tarefa).
- Tarefa vai para o dono certo: o que é da Cristiane (secretária) vai para ela; o que é de advogado vai para o advogado.

Descoberta central da análise: **a conversa está pronta, o "depois" não existe.** As 8 ferramentas do agente só gravam no banco (`recepcao.*`). Os comentários do código dizem "a tarefa no AutoJur sai depois", "o envio ao GED sai depois", "o aviso à secretária sai depois" — e nenhum dos 97 workflows faz esse "depois". Hoje, um pedido registrado pelo agente não chega a ninguém.

## O que temos × o que falta

| Passo do fluxograma v2 | Situação | Onde está / o que falta |
|---|---|---|
| Cliente inicia contato | ✅ pronto (caixa de teste) | `REC · Entrada · Caixa`. Falta o WhatsApp real (doc 04). |
| Informa: atendimento virtual | ✅ pronto | Regra de transparência do texto 1.1. |
| Já é cliente? | ✅ automático | O Núcleo reconhece pelo telefone (cobre ~metade dos clientes). |
| Consultar processo → Validar identidade | ⚠️ construído, **bloqueado** | `verificar_identidade` usa nascimento + 3 dígitos do CPF (sem nº do processo). O AutoJur não envia a data de nascimento; pedido ao suporte parado desde 12/10. |
| Ver movimentação | ❌ não existe | `consultar_minhas_pastas` só devolve situação e assunto, e está bloqueada (falta o código do cliente na pasta). O espelho não tem movimentações (`esp.pasta/tarefa/informacao/pessoa` apenas). |
| Enviar documentos (cliente) | ⚠️ metade | `registrar_documento` grava em `recepcao.documento`. **Falta enviar ao GED.** |
| Abrir tarefa p/ advogado | ⚠️ metade | `registrar_solicitacao` grava em `recepcao.solicitacao`. **Falta criar a tarefa no AutoJur.** |
| Explicar / Coletar dados / Relatar (novo) | ✅ pronto | `registrar_triagem` + 16 roteiros. |
| Só dúvida ou necessidade? → consulta pode ser cobrada | ⚠️ parcial | A base tem o aviso "consulta para esclarecimento de dúvidas", mas não é um passo explícito nem fica gravado na triagem. |
| Enviar documentos (novo) | ⚠️ metade | Ficam só na caixa do Chatwoot (`situacao = 'na_caixa'`). |
| Abrir pasta de prospecção | ❌ não existe | A API permite (`importador/pessoa`, `importador/pasta`; a chave tem as permissões). Nada construído. |
| Tarefa p/ Cristiane | ❌ não existe | Padrão já aprovado e testado em `REC · Teste · Escrita no AutoJur` (Cloud). |
| Agendar → Sugerir data | ✅ pronto | `consultar_horarios_disponiveis` (3 horários, sala única). |
| Avisar: pré-agendamento · sala de reuniões | ⚠️ conferir texto | `pre_agendar_consulta` devolve `pendente_confirmacao` e a modalidade. Hoje exige protocolo de triagem (ou seja, nasceu para o não cliente). |
| Equipe valida a data | ❌ não existe | O pré-agendamento fica `pendente_confirmacao` para sempre; ninguém é avisado. |
| Outra situação → humano | ✅ pronto | `transferir_para_humano` + ficha. |
| Alerta quando o agente falha | ❌ não existe | Achados V1/V2/V3 do doc 05. |

## Abordagem

Construir **workflows novos na VPS** (`n8n.hsadv.cloud`), com prefixo `ATOM · REC ·`, que leem as tabelas `recepcao.*` e fazem o "depois". Não tocar no conteúdo dos 21 workflows gerados. A VPS já tem as credenciais do banco do agente e do Chatwoot; só falta uma credencial do AutoJur, criada pela API.

**Limite que o acesso por API não resolve:** o texto do agente e os contratos das ferramentas são lidos do GitHub do Dr. Fábio, em commit e impressão fixados (`REC · Especificação`). Mudar fala ou regra do agente pelo n8n quebraria essa trava e seria sobrescrito na próxima publicação. Essas mudanças vão como um pacote de pedido a ele (Fase 3).

### Fase 0 — Conferir antes de construir (só leitura)
1. Ler o esquema `recepcao` (colunas de `solicitacao`, `documento`, `pre_agendamento`, `triagem`; permissões do usuário do agente), por um workflow temporário com webhook na VPS (criar, chamar, apagar).
   → verificar: sei onde marcar "despachado". Se não houver coluna, criar a tabela `recepcao.despacho (tipo, registro_id, protocolo, feito_em, resposta)`.
2. Levantar no espelho (Cloud) os valores válidos de `tipo_pasta`, `situacao_pasta` e eventos de tarefa, para a pasta de prospecção e a tarefa de agenda.
3. Rodar 3 conversas pelo `REC · Teste · Conversa`: não cliente com dúvida, não cliente com necessidade, cliente pedindo agendamento.
   → verificar: anoto o que o agente já diz sobre consulta cobrada, pré-agendamento e agendamento do cliente. Isso define o tamanho da Fase 3.
4. Conferir por que a VPS tem zero execuções guardadas (`REC · Diagnóstico · Instância`).

### Fase 1 — Despacho: o "depois" que falta (núcleo do trabalho)
Credencial nova na VPS: `AutoJur API - Recepção` (header `Chave-Api`; valor vem do cofre da ATOM, nunca do repositório).

Padrão reaproveitado de `REC · Teste · Escrita no AutoJur` e `AJ · Baixas · Lançar Tarefas` (Cloud): TAG `Recepção Virtual`, tipo `Providência Interna`, header `nome_lote` + `migracao_id` = protocolo (o AutoJur recusa repetição), GED com `modulo=TAREFA`, `registro` = uuid da tarefa, `id-migracao`.

| Workflow | Gatilho | O que faz | Para quem |
|---|---|---|---|
| `ATOM · REC · Despacho · Tarefas` | a cada 5 min | Lê `recepcao.solicitacao` não despachada → `POST importador/tarefa` | Com pasta: responsável da pasta. Sem pasta: Cristiane Schramm |
| `ATOM · REC · Despacho · Documentos` | a cada 5 min | Lê `recepcao.documento` recebido → cria tarefa "Análise de Documentos" → baixa o arquivo do Chatwoot → `POST /ged` | Idem |
| `ATOM · REC · Despacho · Prospecção` | a cada 5 min | Lê `recepcao.triagem` não despachada → confere se o telefone já tem cadastro → `POST importador/pessoa` → `POST importador/pasta` (prospecção, com relato, parte contrária e cidade) → tarefa com a ficha → documentos da conversa no GED | Cristiane Schramm |
| `ATOM · REC · Despacho · Agendamento` | a cada 5 min + webhook `GET /rec-agendamento` com senha | Lê `recepcao.pre_agendamento` pendente → tarefa "Confirmar pré-agendamento" com data, hora, advogado, modalidade e links Confirmar/Recusar. **Confirmar:** marca `confirmado`, cria o compromisso na agenda do advogado (`local: Sala de reuniões` se presencial) e avisa o cliente pelo Chatwoot. **Recusar:** marca `cancelado` e deixa nota para a Cristiane remarcar | Cristiane confirma; compromisso vai para o advogado |

→ verificar cada um com o cliente fictício "TESTE ASSISTENTE VIRTUAL": rodar duas vezes e conferir no AutoJur que só existe **uma** tarefa/pasta/arquivo.

### Fase 2 — Rede de segurança (achados do doc 05)
1. `ATOM · REC · Vigia` (errorTrigger): nota privada na conversa com o erro, passa a conversa para a equipe e envia a mensagem padrão de indisponibilidade.
2. Apontar `errorWorkflow` nos 13 ativos da VPS e `executionTimeout` no Núcleo e no Entrada. É só configuração, mas o gerador sobrescreve: entra no pacote da Fase 3.
3. Cloud: apontar o `AJ · Vigia da Sincronização` em Intimações Judiciais, Portal e Conferência Diária.
→ verificar: forçar um erro numa conversa de teste e ver a nota e a transferência.

### Fase 3 — Pacote de pedido ao Dr. Fábio (texto e regras do agente)
Um documento só, com o que a Fase 0 confirmar:
- Passo explícito "só dúvida ou necessidade?" + aviso de que a consulta pode ser cobrada; campo `tipo_demanda` em `registrar_triagem`.
- Fala do agendamento: "é um pré-agendamento, a equipe confirma; local: sala de reuniões".
- Agendamento também para cliente existente (hoje `pre_agendar_consulta` exige protocolo de triagem).
- ADR 0004: registrar que pessoa e pasta de prospecção passam a ser criadas pelo despacho.
- Incluir `errorWorkflow` e timeout no gerador.

### Fase 4 — Consultar processo e ver movimentação (depende de terceiros)
- Gestão envia o pedido ao suporte do AutoJur (data de nascimento + código do cliente principal). Sem isso, a verificação e a consulta continuam indisponíveis.
- Criar no painel do AutoJur a consulta de movimentações → cadastrar em `sync.consulta` (o Orquestrador é dirigido por tabela) → visão `recepcao.v_movimentacao` → ferramenta nova pelo repositório.
- Curador decide o que da movimentação pode ser mostrado ao cliente (regra de não dar consultoria).

### Fase 5 — WhatsApp real
Segue o doc `hsadv/docs/04-plano-acao-whatsapp.md` (fases 2 a 4), sem mudança. As Fases 1 e 2 daqui fecham a "Fase 1" de lá.

## Ordem
Fase 0 → Fase 1 (Tarefas → Documentos → Prospecção → Agendamento) → Fase 2 → Fase 3 em paralelo desde a Fase 0 → Fase 4 e 5 quando os terceiros responderem.

Situação: plano guardado em 11/12/2026, aguardando ordem do Lucas para executar.

## Arquivos e referências
- Fluxo: `hsadv/docs/fluxo/fluxo-atendimento-v2.{svg,html,png}`
- Diagnóstico: `hsadv/docs/05-diagnostico-instancias.md`
- API AutoJur: `hsadv/docs/03-api-autojur.md`, `hsadv/autojur/swagger.json` (`ImportadorPessoa`, `ImportadorPasta`, `ImportadorTarefa`, `/ged`)
- Ferramentas do agente: `hsadv/n8n/workflows/*Ferramenta*.json`
- Modelo de escrita: workflow `REC · Teste · Escrita no AutoJur` (Cloud, id `9LZh5F1NTq7Q0KtN`)
- Novos workflows: exportar para `hsadv/n8n/atom/` a cada versão. Nenhuma chave no repositório.

## Riscos
- **Cadastro duplicado** ao criar pessoa sem CPF (o agente não coleta CPF de não cliente). Mitigação: conferir telefone no espelho antes; `migracao_id` = protocolo.
- **Tarefa criada pela API não se apaga**, só se cancela na tela. Todo teste usa o cliente fictício.
- **Governança:** criar pessoa/pasta contraria o ADR 0004 vigente. O Lucas decidiu seguir; o Dr. Fábio precisa saber antes de ligar em produção.
- **Permissão no banco:** o usuário do agente pode não conseguir criar a tabela de despacho. Plano B: guardar o controle em Data Table do n8n.

## Verificação ponta a ponta
1. Não cliente, necessidade, com documento → no AutoJur: pessoa, pasta de prospecção, tarefa da Cristiane com o anexo.
2. Não cliente, pré-agendamento → tarefa da Cristiane → clicar Confirmar → compromisso na agenda do advogado + mensagem ao cliente no Chatwoot.
3. Cliente fictício envia documento → tarefa "Análise de Documentos" + arquivo no GED.
4. Rodar cada despacho de novo → nada duplicado.
5. Erro forçado no Núcleo → nota privada, conversa com a equipe, mensagem padrão.
