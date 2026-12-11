# Plano — Agente de recepção do HSADV no WhatsApp do escritório (v2 do plano)

## Contexto

O Lucas definiu o escopo: o nosso agente é **só a recepção** (o bloco verde do desenho "Fluxograma de Atendimento do Escritório"). Ele fica ligado ao WhatsApp do escritório, atende conforme o fluxograma v2 (`hsadv/docs/fluxo/`) e entrega o caso triado à pessoa certa.

Decisões do Lucas nesta conversa:
- Aproveitar o agente que **já existe** na VPS `n8n.hsadv.cloud` (21 workflows `REC ·`, Claude, 8 ferramentas).
- Canal: a instância **Evolution API** "Hostins Schramm" (servidor `34.39.208.18`, administrado pelo Lucas), já conectada ao número do escritório.
- **Sem Chatwoot.** Ele sai do fluxo; a limpeza fica como tarefa para depois.
- Começar respondendo **só a números de teste**.
- O agente **cria pessoa e pasta de prospecção** no AutoJur.
- Tarefa vai para o dono certo: Cristiane (secretária) ou o advogado.
- A ATOM executa direto nos n8n, pelas APIs.

O que a análise mostrou:
1. **O cérebro não depende do Chatwoot.** O `REC · Agente · Núcleo` só chama a Anthropic e o banco. Recebe `{conversa_externa, contato_externo, telefone, mensagens:[], reprocessar:true, simular_ferramentas:false}` e devolve `{resultado, resposta, transferida, motivos, pendentes, sessao_id, ...}`. Só três workflows são amarrados ao Chatwoot: `REC · Entrada · Caixa`, `REC · Envio · Caixa` e `REC · Ficha · Caixa`. Dá para trocar a porta de entrada e saída sem tocar no Núcleo nem nas ferramentas.
2. **O "depois" não existe.** As ferramentas só gravam em `recepcao.*`. Tarefa no AutoJur, envio de documento, aviso de agendamento: nenhum dos 97 workflows faz. Hoje um pedido registrado não chega a ninguém.
3. **Recebimento de arquivo também não existe.** Nenhum workflow grava `midia_externa`; `registrar_documento` nunca encontra arquivo.
4. **Evolution hoje:** conectada, sem webhook, sem integração ligada, `groupsIgnore: false`, servidor em HTTP sem cadeado.

## O que temos × o que falta

| Passo do fluxograma v2 | Situação | O que falta |
|---|---|---|
| Cliente inicia contato (WhatsApp) | ❌ | Porta de entrada e saída pela Evolution (Fase 1) |
| Informa: atendimento virtual | ✅ | — |
| Já é cliente? | ✅ pelo telefone | — |
| Triagem do novo (explicar, coletar, relatar) | ✅ | — |
| Só dúvida ou necessidade? → consulta cobrada | ⚠️ parcial | Passo explícito no texto (Fase 4) |
| Enviar documentos | ❌ | Gravar o arquivo na entrada (Fase 1) + enviar ao AutoJur (Fase 2) |
| Abrir tarefa p/ advogado | ⚠️ grava no banco | Criar a tarefa no AutoJur (Fase 2) |
| Pasta de prospecção + tarefa p/ Cristiane | ❌ | Fase 2 |
| Agendar → sugerir data | ✅ | — |
| Avisar: pré-agendamento · sala de reuniões | ⚠️ conferir texto | Fase 0 confere; Fase 4 ajusta |
| Equipe valida a data | ❌ | Fase 2 |
| Consultar processo / ver movimentação | ⛔ bloqueado | AutoJur não envia nascimento nem código do cliente; sem movimentações no banco (Fase 5) |
| Outra situação → humano | ⚠️ | Sem Chatwoot, "passar para humano" precisa de novo desenho (Fase 1) |
| Alerta quando o agente falha | ❌ | Fase 3 |

## Abordagem

Workflows **novos** na VPS, prefixo `ATOM · REC ·`. Nenhuma edição no conteúdo dos 21 gerados. Duas credenciais novas na VPS, criadas pela API, com valores do cofre da ATOM (nunca no repositório): `Evolution API - HSADV` (header `apikey`) e `AutoJur API - Recepção` (header `Chave-Api`).

**Limite que a API não resolve:** o texto do agente e os contratos das ferramentas vêm do GitHub do Dr. Fábio, com commit e impressão fixados (`REC · Especificação`). Mudança de fala ou de regra vai como pedido a ele (Fase 4).

### Fase 0 — Conferir antes de construir (só leitura)
1. Esquema `recepcao` (colunas de `sessao`, `mensagem`, `solicitacao`, `documento`, `pre_agendamento`, `triagem`; permissões do usuário do agente), por workflow temporário com webhook (criar, chamar, apagar).
   → verificar: sei onde marcar "despachado"; se não houver coluna, tabela `recepcao.despacho` ou Data Table do n8n.
2. Valores válidos no espelho (Cloud) de `tipo_pasta`, `situacao_pasta` e eventos de tarefa.
3. Três conversas pelo `REC · Teste · Conversa`: não cliente com dúvida, não cliente com necessidade, cliente pedindo agendamento.
   → verificar: o que o agente já diz sobre consulta cobrada e pré-agendamento. Define o tamanho da Fase 4.
4. Por que a VPS guarda zero execuções (`REC · Diagnóstico · Instância`).
5. Formato real do webhook da Evolution 2.3.7 (`messages.upsert`): onde vem o telefone (`remoteJid` / `@lid`), `fromMe`, mídia.

### Fase 1 — Canal: WhatsApp pela Evolution, só números de teste
Pré-requisitos no servidor da Evolution (Lucas): domínio com **HTTPS**; `groupsIgnore: true`.

| Workflow novo | O que faz |
|---|---|
| `ATOM · REC · Entrada · WhatsApp` | Webhook `POST /rec-whatsapp` com segredo no cabeçalho. Descarta grupo, status e mensagem nossa. **Só segue se o número estiver na lista de teste.** Grava sessão e mensagem com o mesmo SQL do `REC · Entrada · Caixa` (`conversa_externa = wa-<número>`), incluindo `midia_externa` quando vier arquivo. Janela de silêncio de 10 s. Se a sessão está com humano, para. Chama o Núcleo com o mesmo contrato. Envia a resposta por `POST /message/sendText`. |
| (mesmo workflow) Humano assume | Mensagem enviada do celular ou WhatsApp Web do escritório (`fromMe` que não saiu da nossa API) marca `atribuida_a_humano = true`: o agente cala naquela conversa. Volta ao agente quando a sessão encerra por inatividade (regra que já existe). |
| (mesmo workflow) Transferência | Quando o Núcleo devolve `transferida`, avisa a Cristiane (tarefa no AutoJur pela Fase 2; até lá, mensagem de WhatsApp para um número interno). |

Reuso: SQL de `Encerrar sessões inativas`, `Gravar a mensagem`, `Mensagem mais nova?` e `Marcar atribuição` de `hsadv/n8n/workflows/6UdUXR1N02OTRolO__REC____Entrada____Caixa.json`.

Configurar na Evolution: webhook da instância apontando para a VPS, só o evento `MESSAGES_UPSERT`.

→ verificar: número de teste manda "oi" e recebe a apresentação; número fora da lista não recebe nada e nada é gravado; duas mensagens seguidas geram uma resposta; resposta do celular do escritório cala o agente.

Fora da v1: áudio (o agente não ouve; fica para depois decidir transcrição) e ficha de atendimento completa (clonar `REC · Ficha · Caixa` trocando só o nó final, depois da Fase 2).

### Fase 2 — Despacho: a entrega para o AutoJur
Padrão reaproveitado de `REC · Teste · Escrita no AutoJur` (Cloud, id `9LZh5F1NTq7Q0KtN`) e `AJ · Baixas · Lançar Tarefas`: TAG `Recepção Virtual`, tipo `Providência Interna`, cabeçalho `nome_lote` + `migracao_id` = protocolo (o AutoJur recusa repetição), GED com `modulo=TAREFA`, `registro` = uuid da tarefa.

| Workflow novo | Gatilho | O que faz | Para quem |
|---|---|---|---|
| `ATOM · REC · Despacho · Tarefas` | 5 min | `recepcao.solicitacao` nova → `POST importador/tarefa` | Com pasta: responsável da pasta. Sem pasta: Cristiane Schramm |
| `ATOM · REC · Despacho · Documentos` | 5 min | `recepcao.documento` novo → tarefa "Análise de Documentos" → baixa o arquivo na Evolution (`getBase64FromMediaMessage`) → `POST /ged` | Idem |
| `ATOM · REC · Despacho · Prospecção` | 5 min | `recepcao.triagem` nova → confere se o telefone já tem cadastro → `POST importador/pessoa` → `POST importador/pasta` (prospecção: relato, parte contrária, cidade) → tarefa com o resumo → arquivos da conversa no GED | Cristiane Schramm |
| `ATOM · REC · Despacho · Agendamento` | 5 min + webhook `GET /rec-agendamento` com senha | `recepcao.pre_agendamento` pendente → tarefa "Confirmar pré-agendamento" com data, hora, advogado, modalidade e links Confirmar/Recusar. **Confirmar:** marca `confirmado`, cria o compromisso na agenda do advogado (`local: Sala de reuniões` se presencial) e avisa o cliente pelo WhatsApp. **Recusar:** marca `cancelado` e deixa a remarcação com a Cristiane | Cristiane confirma; compromisso do advogado |

→ verificar com o cliente fictício "TESTE ASSISTENTE VIRTUAL": rodar cada um duas vezes e ver no AutoJur **uma** tarefa/pasta/arquivo.

### Fase 3 — Rede de segurança
1. `ATOM · REC · Vigia` (errorTrigger): avisa um número interno pelo WhatsApp, marca a conversa como com humano e envia a mensagem padrão de indisponibilidade.
2. Ligar o Vigia como `errorWorkflow` nos workflows novos e nos ativos da VPS; `executionTimeout` no Núcleo. Nos gerados é só configuração, mas o gerador sobrescreve: entra no pacote da Fase 4.
3. Cloud: apontar o `AJ · Vigia da Sincronização` em Intimações Judiciais, Portal e Conferência Diária.
→ verificar: erro forçado numa conversa de teste gera o aviso e cala o agente.

### Fase 4 — Pacote de pedido ao Dr. Fábio (texto e regras)
- Passo "só dúvida ou necessidade?" + aviso de consulta cobrada; campo `tipo_demanda` em `registrar_triagem`.
- Fala do agendamento: "é um pré-agendamento, a equipe confirma; local: sala de reuniões".
- Agendamento também para cliente existente (`pre_agendar_consulta` exige protocolo de triagem).
- Registrar as mudanças de arquitetura: canal Evolution sem Chatwoot (substitui a caixa e o modo copiloto do ADR 0006) e criação de pessoa/pasta pelo despacho (ADR 0004).
- `errorWorkflow` e timeout no gerador.

### Fase 5 — Consultar processo e ver movimentação (depende de terceiros)
- Gestão envia o pedido ao suporte do AutoJur (data de nascimento + código do cliente principal).
- Criar no painel do AutoJur a consulta de movimentações → cadastrar em `sync.consulta` → visão `recepcao.v_movimentacao` → ferramenta nova pelo repositório.
- Curador decide o que da movimentação pode ser mostrado.

### Abertura gradual
Depois das Fases 1 a 3 aprovadas nos números de teste: ampliar a lista aos poucos (primeiro contatos novos, depois clientes). Critério de cada passo fica com o Lucas.

### Tarefa guardada — limpar o Chatwoot do fluxo (depois)
Despublicar `REC · Entrada · Caixa`, `REC · Envio · Caixa`, `REC · Ficha · Caixa`, `REC · Teste · Caixa`, `REC · Diagnóstico · Chatwoot` e `REC · Diagnóstico · Assinatura`; remover a credencial `Chatwoot - Assistente`; pedir ao Dr. Fábio a retirada do bloco `caixa` da especificação; atualizar os docs 02 e 04. Só depois de o canal novo estar estável.

## Ordem
Fase 0 → Fase 1 → Fase 2 (Tarefas → Documentos → Prospecção → Agendamento) → Fase 3 → abertura gradual. Fase 4 corre em paralelo desde a Fase 0. Fase 5 quando os terceiros responderem.

Situação: aprovado pelo Lucas em 11/12/2026, em execução. A chave da Evolution e as demais ficam fora do repositório.

## Arquivos e referências
- Fluxo: `hsadv/docs/fluxo/fluxo-atendimento-v2.{svg,html,png}`
- Diagnóstico: `hsadv/docs/05-diagnostico-instancias.md`
- API AutoJur: `hsadv/docs/03-api-autojur.md`, `hsadv/autojur/swagger.json`
- Contrato do Núcleo e SQL de sessão: `hsadv/n8n/workflows/6UdUXR1N02OTRolO__REC____Entrada____Caixa.json`
- Ferramentas: `hsadv/n8n/workflows/*Ferramenta*.json`
- Novos workflows: exportar para `hsadv/n8n/atom/` a cada versão.

## Riscos
- **Número real, conexão não oficial.** A Evolution não é a API oficial da Meta; há risco de bloqueio do número principal do escritório. Mitigação: volume baixo, sem disparo em massa, só resposta a quem escreveu.
- **Servidor em HTTP.** Mensagens de clientes e a chave trafegam abertas até o HTTPS entrar. É pré-requisito da Fase 1; trocar a chave da instância depois.
- **Sem copiloto.** Sem Chatwoot não há rascunho para a Cristiane revisar; a proteção passa a ser a lista de números e o "humano assume".
- **Governança.** O projeto aprovado pelo Dr. Fábio prevê Chatwoot, copiloto e escrita só de tarefa/GED. Este plano muda os três por decisão do Lucas; ele precisa saber antes de abrir a clientes reais.
- **Cadastro duplicado** ao criar pessoa sem CPF. Mitigação: conferir telefone no espelho; `migracao_id` = protocolo.
- **Tarefa criada pela API não se apaga.** Todo teste usa o cliente fictício.

## Verificação ponta a ponta (pelo WhatsApp, número de teste)
1. Não cliente, necessidade, com documento → pessoa, pasta de prospecção e tarefa da Cristiane com o anexo no AutoJur.
2. Não cliente, pré-agendamento → tarefa da Cristiane → Confirmar → compromisso na agenda + mensagem de confirmação no WhatsApp.
3. Cliente fictício envia documento → tarefa "Análise de Documentos" + arquivo no GED.
4. Número fora da lista → nenhuma resposta, nada gravado.
5. Resposta manual do celular do escritório → agente cala.
6. Rodar cada despacho de novo → nada duplicado.
7. Erro forçado no Núcleo → aviso interno, conversa com humano, mensagem padrão.
