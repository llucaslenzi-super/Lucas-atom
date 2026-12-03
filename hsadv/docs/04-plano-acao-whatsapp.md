# HSADV — Plano de ação: Agente de Recepção no WhatsApp de atendimento

> Plano para levar o Agente de Recepção do estado atual (homologação na caixa de teste do Chatwoot) até atendimento real no WhatsApp oficial, com segurança e conformidade. Baseado no inventário do projeto (documento 13) e organizado nas etapas 5→6→7→8→9→10 que o projeto já prevê. Rascunho de trabalho da ATOM — v0.1, 03/12/2026.

## Estado atual (ponto de partida)
Agente roda ponta a ponta na **caixa de teste** do Chatwoot (tipo API, não alcança ninguém), com Claude Opus 5.5, spec 1.1, 8 ferramentas e ficha de atendimento funcionando. Modo homologação, 1 mensagem por resposta. Etapa 5 em andamento desde 18/11/2026.

## Pré-requisitos / decisões
| # | Decisão | Quem | Por quê |
|---|---|---|---|
| D1 | Número do WhatsApp: **novo dedicado** vs portar o oficial | Gestão | Portar pro Cloud API tira o número de qualquer outro uso; número novo é mais seguro no piloto |
| D2 | Plano do Chatwoot (*Startups* **não tem Teams**) | Gestão | Roteamento/transferência pra equipe depende disso ao escalar |
| D3 | Entrada em produção em **copiloto** (agente sugere, secretária envia) | Curador | Padrão do projeto (ADR 0006); mais seguro p/ advocacia |

## Fase 1 — Fechar a Etapa 5 (pré-requisito de segurança) · ATOM · portão: curador
- [ ] Escrita no AutoJur ligada ao agente: `POST /importador/tarefa` + `POST /ged` nas ferramentas da VPS (hoje só teste isolado). API já mapeada e validada.
- [ ] Degradação / Vigia: mensagem padrão + fila da equipe + alerta quando modelo/banco/servidor falham.
- [ ] Teto de gasto confirmado no console Anthropic (R$ 500/mês, alerta 80%) com corte automático.
- [ ] Portão Etapa 5: bateria completa pelo workflow (com casos de sistema) + teste de carga do servidor.

## Fase 2 — Canal WhatsApp (Etapa 6) · Gestão (Meta) + ATOM · portão: conversa real de teste aprovada
- [ ] Meta/WhatsApp Cloud API: criar app, WABA, verificar negócio, cadastrar **número de teste**.
- [ ] Chatwoot inbox real (WhatsApp Cloud API, não a caixa de teste "API"); apontar webhook `rec-caixa-entrada` e conferir token do robô.
- [ ] Nome de exibição / perfil do WhatsApp aprovados pela Meta.
- [ ] Testes ponta a ponta no número de teste: contato novo, pedido de humano, mensagens em sequência (agregação), **áudio**, documento (→GED), transferência e devolução.
- [ ] Promover para número de produção após D1 + aprovação Meta.

## Fase 3 — Conformidade antes de usuário real (Etapa 7) — bloqueante · Curador/Gestão
- [ ] Política de privacidade publicada (fechar fornecedores: OpenAI→Anthropic, Hostinger, assinatura eletrônica).
- [ ] Termo de ciência e consentimento sobre uso de IA (Recomendação CFOAB 001/2024) no fluxo.
- [ ] Mensagem de transparência ("sou assistente virtual") — já na spec 1.1; confirmar.
- [ ] Retenção aprovada aplicada (execuções 7 dias; prazos LGPD).
- [ ] Testes adversariais (fraude, terceiros, parte contrária).

## Fase 4 — Piloto em copiloto (Etapa 8) · 2–4 semanas · ATOM + secretária · portão: métricas + curador
- [ ] Agente responde como nota interna; secretária revisa e envia (número real, humano no gatilho).
- [ ] Secretária como administradora da conta Chatwoot.
- [ ] Métricas: tempo de resposta, % correto, falsos positivos de fraude/urgência, custo real vs teto.
- [ ] Curadoria semanal + regressão da bateria a cada mudança.

## Fase 5 — Autonomia gradual (Etapa 9) · Curador libera por tipo
- [ ] Liberar autonomia por tipo (FAQ/horário/novo contato primeiro; cliente identificado e financeiro por último).
- [ ] Kill-switch sempre ativo: teto de gasto, Vigia, "humano a pedido".

## Fase 6 — Operação contínua (Etapa 10)
- [ ] Curadoria semanal, atualização da base, regressão a cada alteração, relatório mensal pra gestão.

## Riscos / dependências
- 🔴 Aprovação da Meta (verificação de negócio + número) tem prazo próprio — começar cedo.
- 🟠 Suporte AutoJur pendente: sem os 4 complementos, identificação de cliente nível 2 e consulta de pastas ficam indisponíveis → piloto pode ir ao ar só para novo contato/triagem.
- 🟠 Chatwoot Startups sem Teams (D2): roteamento limitado ao escalar.
- 🟠 Número (D1): decisão irreversível se portar o oficial.

**Caminho mais curto pra "ver no WhatsApp":** Fase 1 → Fase 2 no número de teste → piloto copiloto (Fase 4) no número real.
