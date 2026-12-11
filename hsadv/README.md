# HSADV — Agente de Recepção

Auditoria e documentação do **Agente de Recepção** da **Hostins Schramm Advogados Associados** (HSADV), mantida pela **ATOM**.

> ⚠️ Este repositório é **documentação/auditoria**, não a fonte da verdade do agente. A fonte do agente é o repo do curador `fs1208/ProjetoAgenteRecepcao` (ramo `claude/funny-sagan-1jz480`), de onde os workflows do n8n são **gerados**. Aqui a gente registra, mapeia e acompanha.
>
> **Nenhum segredo neste repo.** API keys (n8n `X-N8N-API-KEY`, AutoJur `Chave-Api`, tokens) ficam no cofre da ATOM e nas credenciais do n8n.

## Estrutura

| Caminho | O que é |
|---|---|
| `docs/01-inventario-projeto.md` | Inventário completo do projeto (documento 13, v0.1) escrito pelo curador Dr. Fábio Schramm — o contexto autoritativo. |
| `docs/02-estrutura-agente-n8n.md` | Log de estrutura da instância n8n do agente (`n8n.hsadv.cloud`), levantado por mim via REST API e reconciliado com o inventário. |
| `docs/03-api-autojur.md` | Referência de integração da API AutoJur do tenant HSADV (base, auth `Chave-Api`, 18 endpoints, DTOs). Key validada. |
| `docs/04-plano-acao-whatsapp.md` | Plano de ação para colocar o agente num WhatsApp de atendimento. |
| `docs/05-diagnostico-instancias.md` | Diagnóstico dos 97 workflows das duas instâncias (VPS + Cloud), com achados e prioridades. CSV em `n8n/diagnostico-20261211.csv`. |
| `docs/fluxo/` | Fluxograma de atendimento v2 (SVG, HTML, PNG) com as correções do Lucas. |
| `docs/06-plano-construcao-fluxo.md` | Plano de construção: o que o fluxo pede, o que já existe nos n8n e o que falta criar. Guardado, ainda não executado. |
| `autojur/swagger.json` | Contrato Swagger 2.0 público do tenant (`hsadv.autojur.com.br/rest`). |
| `n8n/workflows/` | Os 21 workflows `REC ·` exportados da VPS (JSON). Sem valores de credencial (só referências por nome/id). |
| `n8n/workflows-inventario.ndjson` | Dump cru dos 21 workflows num arquivo (auditoria). |

## Mapa rápido

- **Produto:** assistente de WhatsApp (via Chatwoot) que acolhe, identifica perfil, triagem por área, pré-agenda consulta, recebe documento, registra pedido e transfere à equipe. Não dá consultoria, honorários ou promessa; nunca pede pagamento/PIX/senha.
- **Duas instâncias n8n:** `n8n.hsadv.cloud` (VPS Hostinger = agente) e `hsadv.app.n8n.cloud` (n8n Cloud do escritório = sincronização AutoJur, Vigia, painéis).
- **Núcleo:** laço agêntico pela Anthropic Messages API — **Claude Opus 5.5**. 8 ferramentas (subworkflows).
- **Dados:** espelho do AutoJur no **Supabase** (PostgreSQL 17.6), schema `recepcao`.
- **AutoJur (ADR 0004):** lê só pelo espelho; escreve só por `importador/tarefa` + `GED` (ainda não wirado na VPS — pendência da Etapa 5).
- **Status:** Etapa 5 (protótipo em homologação) em andamento desde 18/11/2026.

## Como reconectar na auditoria (sem segredos aqui)

```bash
# n8n do agente (precisa da X-N8N-API-KEY no cofre)
curl -sS 'https://n8n.hsadv.cloud/api/v1/workflows?limit=1' \
  -H 'accept: application/json' -H "X-N8N-API-KEY: $N8N_HSADV_KEY"

# API AutoJur (precisa da Chave-Api no cofre)
curl -sS 'https://hsadv.autojur.com.br/rest/views/apis-disponiveis' \
  -H "Chave-Api: $AJ_KEY" -H 'accept: application/json'
```

---

_Mantido pela ATOM. Levantamento inicial em 2026-11-30._
