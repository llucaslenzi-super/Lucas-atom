# 05 · Diagnóstico dos workflows — todas as instâncias n8n do HSADV

> Levantamento feito via **n8n Public API** em **11/12/2026**. Só leitura: nada foi alterado.
> Planilha por workflow: [`../n8n/diagnostico-20261211.csv`](../n8n/diagnostico-20261211.csv).
> As chaves de API **não** estão no repositório.

## 1. Instâncias encontradas

| | **VPS (agente)** | **Cloud do escritório** |
|---|---|---|
| Host | `n8n.hsadv.cloud` (self-hosted, Hostinger) | `hsadv.app.n8n.cloud` (n8n Cloud gerenciado) |
| Função | Agente de Recepção (WhatsApp → Chatwoot → Claude) | Automações AutoJur: prazos, baixas, intimações, portal, redes |
| Workflows | **21** | **76** |
| Ativos | 13 | 15 |
| Inativos (fora do arquivo) | 8 | 14 |
| Arquivados | 0 | 47 (62%) |
| Execuções guardadas | **0** | 197 (de 04/12 a 11/12: 194 ok, 3 com erro) |
| Workflow de erro configurado | **0 de 13 ativos** | 11 de 15 ativos (→ `AJ · Vigia da Sincronização`) |
| Credenciais em uso | Postgres - Agente de Recepção, Chatwoot - Assistente, Anthropic - HSADV, OpenAI - HSADV, GitHub - Especificação | Postgres - Espelho AutoJur, OpenAI - HSADV, Radar - Acesso (basic), Gmail HSADV - Envio (SMTP), AutoJur API - Integracao n8n |
| Tags | nenhuma | nenhuma |

Não há outra instância acessível com as chaves recebidas. Se existir uma terceira, falta a URL e a chave dela.

**Segredos:** procurei chaves no corpo dos nós (OpenAI `sk-`, JWT, UUID da AutoJur, campos `password`/`token`) nas duas instâncias. **Não achei nada.** Todas as integrações usam credenciais do n8n.

---

## 2. VPS — `n8n.hsadv.cloud` (Agente de Recepção)

Os 21 workflows usam o prefixo `REC ·` e são **gerados** pelo repositório `fs1208/ProjetoAgenteRecepcao`. Não se edita à mão.

### Mapa

| Camada | Workflows | Estado |
|---|---|---|
| Entrada | `REC · Entrada · Caixa` — webhook `POST /rec-caixa-entrada` (31 nós) | ON |
| Cérebro | `REC · Agente · Núcleo` (28 nós, Claude via Anthropic) | ON |
| Saída | `REC · Envio · Caixa`, `REC · Ficha · Caixa` | ON |
| Regras | `REC · Especificação` (lê a especificação no GitHub) | ON |
| Ferramentas do agente (9) | `verificar_identidade`, `consultar_minhas_pastas`, `consultar_horarios_disponiveis`, `pre_agendar_consulta`, `registrar_triagem`, `registrar_solicitacao`, `registrar_documento`, `transferir_para_humano` | ON (todas chamadas por executeWorkflow) |
| Diagnóstico (5) | Agenda, Assinatura, Chatwoot, Credenciais, Instância | OFF (manual) |
| Teste (3) | Teste · Caixa (`/rec-teste-caixa`), Teste · Conversa (`/rec-teste-conversa`), Teste · Limpeza | OFF |

O fluxo está completo e coerente. A entrada confere a assinatura HMAC do Chatwoot (`x-chatwoot-signature`) no Postgres antes de seguir. O webhook não tem autenticação no n8n, mas a assinatura cobre isso. Há janela de silêncio para juntar mensagens seguidas, atribuição no Chatwoot e uma segunda rodada quando chegam mensagens pendentes.

### Achados

| # | Gravidade | Achado | Recomendação |
|---|---|---|---|
| V1 | 🔴 Alta | **Nenhum workflow ativo tem workflow de erro.** Se o Núcleo ou o Envio falhar, o cliente fica sem resposta e ninguém é avisado. | Criar `REC · Vigia` (errorTrigger → e-mail, Chatwoot ou WhatsApp interno) e ligar nos 13 ativos, pelo gerador do repositório. |
| V2 | 🔴 Alta | **Zero execuções no histórico.** Ou o agente nunca recebeu tráfego real, ou a instância não guarda execuções (`EXECUTIONS_DATA_SAVE_*` / prune). Sem histórico não dá para auditar uma conversa. | Confirmar as variáveis de ambiente do container. Guardar ao menos os erros e, durante a entrada em produção, também as execuções com sucesso. |
| V3 | 🟡 Média | Só 1 workflow ativo tem timeout (`Especificação`, 600 s). O Núcleo chama o modelo em laço e pode prender a fila. | Pôr `executionTimeout` no Núcleo (ex.: 120 s) e no Entrada. |
| V4 | 🟡 Média | Os webhooks de teste (`/rec-teste-*`) também são `auth=none`. Estão OFF hoje. | Manter OFF em produção, ou exigir header. |
| V5 | 🟢 Baixa | Sem tags. | Taguear `producao` / `diagnostico` / `teste` no gerador. |

---

## 3. Cloud — `hsadv.app.n8n.cloud` (Automações do escritório)

### Os 15 ativos (o que realmente roda)

| Workflow | Gatilho | Execuções 7d | Erro → Vigia | Para que serve |
|---|---|---|---|---|
| AJ · Orquestrador de Sincronização | cron 8–18h a cada 2h + madrugada | 57 ✔ | ✔ | Sincroniza AutoJur → espelho Postgres (base de tudo) |
| AJ · Vigia da Sincronização | errorTrigger + 08/14/20h | 21 ✔ | — (é o próprio) | Saúde da sincronização e alerta de erros |
| AJ · Baixas · Repescagem do Datajud | 06:40 + outro horário | 21 ✔ | ✔ | Consulta processos no Datajud/CNJ |
| AJ · Baixas no Tribunal | 03:00 + `GET /baixas-tribunal` | 16 ✔ | ✔ | Painel de baixas (processos encerrados no tribunal) |
| AJ · Intimações Judiciais | `GET /intimacoes` + 2 POST | 16 ✔ | ✘ | Painel de intimações, revisão e conferência |
| AJ · Avisos de Prazo | seg–sex 07:30 / 07:40, seg-qua-sex 07:50 | 13 ✔ | ✔ | E-mail diário de prazos |
| AJ · Radar de Prazos | `GET /radar-prazos` | 11 ✔ | ✔ | Painel de prazos por faixa de cor |
| AJ · Baixas · Evolucao | 21:10 + `GET /baixas-tribunal-graficos` | 8 ✔ | ✔ | Gráficos de evolução das baixas |
| AJ · Portal | `GET /painel` | 7 ✔ | ✘ | Menu do portal interno (`sync.menu`) |
| AJ · Briefing Jurídico | seg–sex 05:00 | 5 ✔ | ✔ | Boletim jurídico com IA (gpt-6.1-sol) |
| AJ · Conferência Diária | seg–sex 07:15 | 5 ✔ | ✘ | Compara o que a equipe fez no AutoJur com as intimações (21 dias) e grava alertas |
| Agente Intimações · Conferência Diária | seg–sex 07:40 | 5 ✔ | ✔ | Minutas de intimação por IA. **Em teste: só envia ao Fábio.** |
| AJ · Baixas · Lançar Tarefas | segunda 08:00 | 1 ✔ | ✔ | **Escreve** tarefas no AutoJur (`importador/tarefa`), teto 15 por semana |
| AJ · Conteúdo para Redes | `GET/POST /briefing-redes` | 1 ✔ | ✔ | Pauta de redes sociais |
| AJ · Rascunhos para Redes | 6 webhooks `/redes-rascunhos/*` (67 nós) | 1 ✔ | ✔ | Gera e publica rascunhos e imagens |

Todos os webhooks ativos usam **Basic Auth** (credencial `Radar - Acesso`). As únicas 3 falhas da semana foram no `REC · Banco · Scripts`, rodado à mão em 10/12, com *statement timeout* no Postgres em consultas de sondagem. Não afetam a produção.

**A produção está saudável:** 194 de 194 execuções de produção deram certo nos últimos 7 dias.

### Achados

| # | Gravidade | Achado | Recomendação |
|---|---|---|---|
| C1 | 🟡 Média | 3 ativos sem workflow de erro: **Intimações Judiciais**, **Portal** e **AJ · Conferência Diária**. Uma falha neles não chega ao Vigia. | Apontar `errorWorkflow` → `AJ · Vigia da Sincronização`. |
| C2 | 🟡 Média | Muito lixo: **47 arquivados** e **14 inativos fora do arquivo**, entre testes, sondas e consoles SQL. Fica difícil saber o que é produção. | Arquivar os 14 inativos (lista abaixo) ou movê-los para uma pasta "Ferramentas". |
| C3 | 🟡 Média | O histórico de execuções guarda só ~7 dias (limite do plano Cloud). | Para auditoria de prazos, gravar o log de cada envio ou lançamento no próprio Postgres. |
| C4 | 🟡 Média | `AJ · Baixas · Lançar Tarefas` é o **único que escreve no AutoJur** automaticamente. Hoje está protegido pelo teto de 15 por semana. | Manter o teto e incluir no Vigia um alerta de "lançou X tarefas". |
| C5 | 🟢 Baixa | `AJ · SQL Avulso` e `AJ · Console SQL` rodam SQL livre no espelho, com credencial de produção. | Manter OFF e restringir quem pode editá-los. |
| C6 | 🟢 Baixa | 4 workflows `REC ·` estão no Cloud (Banco · Scripts, Diagnóstico · VPS, Sonda · Espelho, Teste · Escrita no AutoJur). São utilitários do agente fora do lugar dele. | Manter, mas documentar que são ferramentas de manutenção do agente. |
| C7 | 🟢 Baixa | Sem tags. | Taguear por domínio: `prazos`, `baixas`, `intimacoes`, `redes`, `sync`. |

**Inativos não arquivados (candidatos a limpeza):** AJ · Conferência Diária (teste), AJ · Console SQL (diagnóstico), AJ · Diagnóstico do Portal, AJ · Estrutura do Esquema Briefing, AJ · Inspetor da API, AJ · Reacentuar Resumos, AJ · SQL Avulso, AJ · Sonda · Primeira Leitura, AJ · Teste · Modelo GPT-6.1 Sol no Boletim, Agente Intimações · TESTE pacote 1, REC · Banco · Scripts, REC · Diagnóstico · VPS, REC · Sonda · Espelho, REC · Teste · Escrita no AutoJur.

---

## 4. Visão cruzada

```
WhatsApp ─▶ Chatwoot ─▶ [VPS] REC · Entrada ─▶ Núcleo (Claude) ─▶ Ferramentas ─▶ Postgres recepcao/sync
                                                                        │
AutoJur ◀── importador/tarefa ── [Cloud] Lançar Tarefas                 │ (lê o mesmo espelho)
AutoJur ──▶ [Cloud] Orquestrador ──▶ Postgres espelho ──▶ Radar · Avisos · Baixas · Intimações · Portal
                                         ▲
                       [Cloud] Vigia ────┘  (alertas só cobrem o Cloud)
```

- As duas instâncias **não se chamam em produção**. Só o `REC · Diagnóstico · VPS` (OFF) faz `healthz` no VPS, e o `AJ · Diagnóstico do Portal` testa os próprios painéis.
- O elo entre elas é o **banco**: o Cloud mantém o espelho do AutoJur e o agente do VPS lê dele.
- **Ponto cego:** se a sincronização parar, o Vigia avisa. Se o agente parar, ninguém avisa (V1 + V2).
- A gestão de prazos e tarefas fica **toda no Cloud**. O agente não tem nada disso.

## 5. Prioridades

1. **V1 + V2** — alerta de erro e histórico de execução no VPS. É pré-requisito para pôr o agente no WhatsApp ([doc 04](04-plano-acao-whatsapp.md)).
2. **C1** — ligar o Vigia em Intimações, Portal e Conferência Diária (3 cliques).
3. **V3** — timeout no Núcleo e no Entrada.
4. **C2** — limpeza dos 14 inativos.
5. **C3 / C4** — log de auditoria e alerta de volume no Lançar Tarefas.
6. **V5 / C7** — tags.
