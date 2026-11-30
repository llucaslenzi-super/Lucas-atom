# HSADV — Agente de Recepção (n8n) — Log de Estrutura

> Cliente **HSADV** = **Hostins Schramm Advogados Associados** (`hsadv.adv.br`). Curador do projeto: **Dr. Fábio Schramm**. Produto: **Agente de Recepção** — atende pelo WhatsApp oficial quem procura o escritório: acolhe, identifica o perfil (cliente, novo contato, empresa, terceiro, parte contrária), faz triagem, pré-agenda consulta, recebe documentos, registra pedidos e transfere à equipe. Não dá consultoria jurídica, não fala honorários, não promete resultado, nunca pede pagamento/PIX/senha.
>
> Este arquivo é um **log de análise da estrutura** levantado via REST API em 2026-11-30, **reconciliado com o Inventário do Projeto (documento 13, v0.1, 30/11/2026)** fornecido pelo curador. Não contém segredos.
>
> **Status do projeto:** 10 etapas; 1–4 concluídas; **Etapa 5 (protótipo em homologação) em andamento desde 18/11/2026**. Projeto construído pelo próprio curador com Claude (via MCP); fonte da verdade no repo GitHub (ver §2).

---

## 1. Acesso à instância

| Item | Valor |
|---|---|
| Painel / editor | `https://n8n.hsadv.cloud` (subdomínio `n8n.`, **não** `hsadv.cloud`) |
| API REST (base) | `https://n8n.hsadv.cloud/api/v1` |
| Autenticação | Header `X-N8N-API-KEY: <token>` (JWT da Public API, `aud: public-api`) |
| Tipo de acesso | **Somente via REST API** (não é a instância do MCP, que é a da ATOM/Soul) |
| Edição | Público API ligado (`/api/v1` responde). Projects/Variables/Tags → `403` (sem licença Enterprise) ⇒ n8n **Community/Starter** |
| Usuário | 1 — **Fábio Schramm** · `fabio@hsadv.adv.br` (dono; é o `sub` do JWT) |
| Dev/autor dos workflows | `Fábio Schramm (via MCP)` / GitHub `fs1208` |

### 1.1 As DUAS instâncias n8n do HSADV (não confundir)

| Instância | Onde | Papel |
|---|---|---|
| **n8n próprio do agente** | **`n8n.hsadv.cloud`** (VPS Hostinger KVM2, Campinas-SP, n8n `2.45.7` fixo, Community) | Workflows `REC ·` do agente (os 21 que mapeei). É aqui que rodo via REST API. |
| **n8n Cloud do escritório** | **`hsadv.app.n8n.cloud`** | Sincronização AutoJur→banco (`AJ · Orquestrador de Sincronização`), Vigia, painéis do Portal, utilitários de execução manual (`REC · Banco · Scripts`, `REC · Sonda · Espelho`, `REC · Teste · Escrita no AutoJur`, `REC · Diagnóstico · VPS`). **Ainda não acessado nesta sessão.** |

> ⚠️ Nenhuma das duas é a instância do MCP desta sessão (essa é `atomtecnologia.app.n8n.cloud`, da ATOM/Soul). Houve inclusive um incidente em 27/11 em que o app n8n da Hostinger em `hsadv.cloud` foi confundido com a VPS — **o agente só usa `n8n.hsadv.cloud`**.

> ⚠️ A **API key** é segredo e **não** está versionada neste repo. Guardar no cofre de credenciais da ATOM, não commitar.

### Teste rápido de conexão
```bash
curl -sS -X GET 'https://n8n.hsadv.cloud/api/v1/workflows?limit=1' \
  -H 'accept: application/json' \
  -H "X-N8N-API-KEY: $N8N_HSADV_KEY" -w '\n[HTTP %{http_code}]\n'
# esperado: HTTP 200
```

---

## 2. Fonte da verdade (IMPORTANTE)

Os workflows do n8n são **artefatos gerados**, não editados à mão. Todo sticky note repete *"Gerado por `agente/n8n/montar-*.js`; não editar à mão."*

| Item | Valor |
|---|---|
| Repositório fonte (GitHub) | **`fs1208/ProjetoAgenteRecepcao`** |
| Ramo de desenvolvimento | `claude/funny-sagan-1jz480` (120+ commits, 28/09→30/11/2026) |
| Commit fixado (spec em produção) | `e2678997acc53015e780870d8c26f8faf8fd03b1` · impressão `47fcba60983063e3` |
| Spec em operação | instruções **1.1**, base publicada, contratos **0.13**, parâmetros **0.34**, ficha **0.3** |
| Como é lido | `REC · Especificação` → `GET api.github.com/repos/fs1208/ProjetoAgenteRecepcao/contents/{caminho}?ref={commit}`, confere a "impressão" (fingerprint) e só então entrega a spec ao Núcleo |
| Geradores | `agente/n8n/montar-nucleo.js`, `montar-caixa.js`, `montar-ferramentas.js`; spec por `agente/publicacao/gerar-especificacao.js` |
| Contrato das ferramentas | `agente/ferramentas.json` |
| Procedimento de publicação | `agente/publicacao/README.md` |
| Documentos de referência citados nos nós | documento 00 (testes), 04 (núcleo/caixa), 08 (Chatwoot/custos), 12 (diagnóstico de instância); ADR 0006 |

**Implicação prática:** para mudar comportamento do agente, mexer no repo `fs1208/ProjetoAgenteRecepcao` e republicar — **não** editar os nós direto no n8n (seria sobrescrito na próxima geração).

---

## 3. Arquitetura (fluxo de produção)

```
WhatsApp do cliente
   ↓  (robô de atendimento)
Chatwoot  ──webhook POST /webhook/rec-caixa-entrada──▶  REC · Entrada · Caixa  (31 nós)
                                                          │  confere assinatura (HMAC) no banco
                                                          │  filtra msg do contato, grava, espera janela de silêncio
                                                          │  confere atribuição da conversa
                                                          ├─▶ REC · Especificação   (spec do GitHub @commit fixado)
                                                          ├─▶ REC · Agente · Núcleo  (laço do modelo + ferramentas)
                                                          ├─▶ REC · Envio · Caixa     (publica resposta no Chatwoot)
                                                          └─▶ REC · Ficha · Caixa     (só se transferiu p/ humano; nota interna)
```

- **Núcleo** (v0.4) = laço agêntico pela **Anthropic Messages API** (`api.anthropic.com/v1/messages`), modelo da spec: **Claude Opus 5.5**, esforço médio, raciocínio adaptativo, até 16k tokens/chamada, API `2026-10-21` (ADR 0010, 26/11/2026). O `gpt-6.1-sol` da OpenAI foi o modelo do protótipo (ADR 0008) e **já foi substituído** — a credencial OpenAI está marcada para exclusão.
- **Ferramentas** reais = **8 subworkflows** (§4), chamados **só** pelo Núcleo (dispatch por `workflow_id` resolvido da spec). Em teste, ferramentas são simuladas. O identificador do cliente nunca vem do modelo: cada ferramenta confere a autorização na sessão gravada no banco.
- **Envio**: modos `autônomo`/`homologação` (manda como mensagem, 1 por resposta — custo WhatsApp) e `copiloto` (nota privada p/ equipe revisar). Transferência atribui a conversa à equipe e abre.

---

## 4. Inventário de workflows (21)

### Produção — ativos (13)
| Ativo | Nós | Workflow | ID |
|---|---|---|---|
| ON | 31 | REC · Entrada · Caixa | `6UdUXR1N02OTRolO` |
| ON | 28 | REC · Agente · Núcleo | `6h8pcaxmlHh3wt48` |
| ON | 11 | REC · Ficha · Caixa | `LgV1pwoTzM1zjZfq` |
| ON | 6 | REC · Especificação | `Sn4rUKmDCX5kbxRC` |
| ON | 5 | REC · Envio · Caixa | `3pa2cE3hB8qf7rmz` |
| ON | 6 | REC · Ferramenta · consultar_horarios_disponiveis | `KncKKyUk36CtsuDN` |
| ON | 6 | REC · Ferramenta · consultar_minhas_pastas | `xdq5AE6eamZa7KZj` |
| ON | 6 | REC · Ferramenta · pre_agendar_consulta | `ACMNZPKHJBPp0l5b` |
| ON | 6 | REC · Ferramenta · registrar_documento | `yZCX4CBhOf0I8rqE` |
| ON | 6 | REC · Ferramenta · registrar_solicitacao | `hh51xSDyYZDSca5c` |
| ON | 6 | REC · Ferramenta · verificar_identidade | `y5TxkKfgtg7vCTC9` |
| ON | 5 | REC · Ferramenta · registrar_triagem | `HT0qXodP5STyAUDa` |
| ON | 3 | REC · Ferramenta · transferir_para_humano | `kuoRXldGhshfEkl8` |

### Diagnóstico / Teste — desativados (8)
| Nós | Workflow | ID | Função |
|---|---|---|---|
| 12 | REC · Teste · Caixa | `KlNiUaiNZGPwor1k` | Cliente fictício na caixa de teste (dados fictícios) |
| 6 | REC · Teste · Conversa | `GdCZV6VuPCQkbkUp` | Testa o núcleo com conversa fictícia (ferramentas simuladas) |
| 3 | REC · Teste · Limpeza | `juH8jIZqWVIG9zGR` | Encerra sessões/pré-agendamentos de teste (`teste-`) |
| 6 | REC · Diagnóstico · Credenciais | `3uuEWYQmqPYcDRBM` | Banco + OpenAI + Anthropic |
| 5 | REC · Diagnóstico · Chatwoot | `dwI9qcobVg2nb9mx` | Testa credencial Chatwoot |
| 3 | REC · Diagnóstico · Agenda | `0JlqydhZ1JNhtR6j` | Conta compromissos futuros do AutoJur por tipo |
| 3 | REC · Diagnóstico · Assinatura | `rTyhHFCp6jcYbfCu` | Confere cálculo da assinatura dos webhooks Chatwoot |
| 3 | REC · Diagnóstico · Instância | `WmtXMn7lC2Ov8BqZ` | Base dos webhooks, fuso, isolamento do nó de código |

---

## 5. Webhooks

| Método | Path | Workflow | Uso |
|---|---|---|---|
| POST | `/webhook/rec-caixa-entrada` | REC · Entrada · Caixa | **Produção** — robô Chatwoot |
| POST | `/webhook/rec-teste-conversa` | REC · Teste · Conversa | Teste (manual) |
| POST | `/webhook/rec-teste-caixa` | REC · Teste · Caixa | Teste (manual) |

---

## 6. Credenciais na instância (só nome/tipo — segredos não expostos)

| Tipo | Nome | ID |
|---|---|---|
| `anthropicApi` | Anthropic - HSADV | `skuGplpC5IMVmZm3` |
| `openAiApi` | OpenAI - HSADV | `MXAr0JYoVu6IHdXx` |
| `httpHeaderAuth` | Chatwoot - Assistente (token do robô) | `JIcHRPIKgaEXxhDq` |
| `httpHeaderAuth` | GitHub - Especificação | `IJRUvWYnK44FYEpa` |
| `postgres` | Postgres - Agente de Recepção | `LndNofFMfXGWchc1` |

> A Public API do n8n **não lista credenciais** (apenas criação). Estes são os nomes/IDs referenciados dentro dos workflows da VPS. A credencial OpenAI está **marcada para exclusão** (modelo trocado p/ Anthropic). A credencial **AutoJur** (`Chave-Api`) **não está na VPS ainda** — hoje é usada pelo `REC · Teste · Escrita no AutoJur` no **n8n Cloud do escritório**; precisa ser adicionada à VPS quando a escrita no AutoJur for ligada ao agente (pendência da Etapa 5, §10). O n8n Cloud também tem `Postgres - Espelho AutoJur`.

---

## 7. Modelo de dados — Postgres schema `recepcao`

Banco = **espelho do AutoJur no Supabase** (PostgreSQL **17.6**, região São Paulo). O agente tem esquema próprio `recepcao`, criado/alterado só por **scripts numerados idempotentes (0001–0011)** aplicados pelo workflow `REC · Banco · Scripts` (no n8n Cloud do escritório, execução manual). As visões trazem o **mínimo** (sem nome completo, CPF, telefone, nascimento, e-mail, endereço, valor ou conteúdo de tarefa); verificação de identidade fica numa visão interna fora do alcance do modelo; dados bancários/PIX nunca são gravados.

Levantado pela frequência de referência nas queries dos nós Postgres.

**Tabelas**
- `recepcao.sessao` (22×) — sessão por conversa, com trava
- `recepcao.mensagem` (9×)
- `recepcao.verificacao_tentativa` (7×) — tentativas de verificação de identidade
- `recepcao.pre_agendamento` (7×)
- `recepcao.evento_seguranca` (5×) — incidentes (ex.: transferência por suspeita de fraude)
- `recepcao.triagem` (4×)
- `recepcao.turno` (3×) — turno do agente + custo
- `recepcao.documento` (3×)
- `recepcao.solicitacao` (1×)
- `recepcao.ferramenta_chamada` (1×)

**Views**
- `recepcao.v_agenda_ocupada` (agenda vinda do AutoJur), `recepcao.v_pasta`, `recepcao.v_pessoa`, `recepcao.v_pessoa_interna`, `recepcao.v_telefone`, `recepcao.v_sincronizacao`

**Funções**
- `recepcao.novo_protocolo(...)`, `recepcao.travar_sessao(bigint,text,integer)`, `recepcao.identificar_contato(text)`, `recepcao.conferir_identidade(...)`, `recepcao.conferir_assinatura_caixa(...)`

**Outros schemas:** `sync` (sincronização a partir do AutoJur — `has_schema_privilege('sync','USAGE')`).

---

## 8. Integrações externas

| Serviço | Uso | Onde |
|---|---|---|
| **Chatwoot** | Caixa de atendimento (WhatsApp). Recebe webhook; responde via `POST /api/v1/accounts/{conta}/conversations/{id}/messages`, `/toggle_status`, `/assignments` | Entrada/Envio/Ficha · Caixa |
| **Anthropic** | Laço do modelo (Messages API) + redação da ficha | Núcleo, Ficha |
| **OpenAI** | Modelo alternativo (`gpt-6.1-sol`) | Núcleo / diagnóstico |
| **GitHub** | Lê a especificação no commit fixado | Especificação |
| **AutoJur** | Pastas/processos, pessoas, agenda. **Leitura** via schema `sync` (espelho no Postgres); **escrita** via API REST `https://hsadv.autojur.com.br/rest` (header `Chave-Api`). Ver `DOCUMENTACAO_API_AUTOJUR_HSADV.md` | Ferramentas + banco |

---

## 9. Tipos de nó usados (freq)

```
52 code · 31 postgres · 21 stickyNote · 13 if · 13 httpRequest
12 executeWorkflowTrigger · 12 executeWorkflow · 7 manualTrigger · 3 webhook · 2 wait
```

---

## 10. Pendências / a confirmar

**Já resolvido nesta sessão**
- [x] API AutoJur mapeada (`https://hsadv.autojur.com.br/rest`, header `Chave-Api`) e key validada (HTTP 200). Ver `DOCUMENTACAO_API_AUTOJUR_HSADV.md`.

**Construção pendente da Etapa 5 (do inventário §13.3) — é o próximo trabalho**
- [ ] **Ligar a escrita no AutoJur ao agente**: criar tarefa pelo importador (`POST /importador/tarefa`) e enviar documento recebido ao GED (`POST /ged`) — hoje só existe o teste isolado no n8n Cloud; falta wirar nas ferramentas `registrar_documento`/transferência da VPS.
- [ ] **Degradação**: mensagem padrão + fila da equipe + alerta pelo Vigia quando modelo/banco/servidor falharem.
- [ ] **Número de teste do WhatsApp** e o caminho real da mensagem (hoje roda na caixa de teste API do Chatwoot).
- [ ] **Portão da Etapa 5**: bateria completa pelo workflow (com casos de sistema) + teste de carga do servidor.

**Infra / acesso**
- [ ] Acesso ao repo fonte `fs1208/ProjetoAgenteRecepcao` (ramo `claude/funny-sagan-1jz480`) — hoje não anexado a esta sessão.
- [ ] Acesso ao n8n Cloud do escritório `hsadv.app.n8n.cloud` (sincronização/Vigia/painéis).
- [ ] Guardar a API key do n8n HSADV e a `Chave-Api` do AutoJur no cofre da ATOM (não versionar).

**Decisão do curador em aberto (inventário §13.1)**
- [ ] Ajustes do texto de instruções 1.2 (Q-57): aprovar textos, autorizar bateria completa (~159 conversas, ~US$ 12–13,50) e ordenar publicação.

---

_Levantado via REST API do n8n (`n8n.hsadv.cloud`) em 2026-11-30. Extrações brutas (JSON por workflow + inventário) salvas no scratchpad da sessão._
