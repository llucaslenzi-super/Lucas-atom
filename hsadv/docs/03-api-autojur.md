# HSADV — API AutoJur — Referência de Integração

> API REST do tenant **AutoJur** do HSADV (produto da **PerceptVision**). Mapeada e validada via `swagger.json` em 2026-11-30. É por aqui que o Agente de Recepção **escreve** no AutoJur (pessoas, pastas, tarefas, movimentações, informações, financeiro, GED) e **lê** consultas configuradas. Sem segredos neste arquivo.

---

## 1. Conexão

| Item | Valor |
|---|---|
| Base URL | **`https://hsadv.autojur.com.br/rest`** |
| Host / tenant | `hsadv.autojur.com.br` (subdomínio por escritório; multi-tenant) |
| Protocolo | HTTPS · Apache + Java/JSF + **RESTEasy (JAX-RS)** |
| Contrato | `GET https://hsadv.autojur.com.br/rest/swagger.json` (Swagger 2.0, público, sem auth) |
| Fornecedor | AutoJur / PerceptVision (`autojur.com.br` → `perceptvision.com.br`) |

### Autenticação
Por **header**, em todos os endpoints:

| Header | Obrigatório | Função |
|---|---|---|
| `Chave-Api` | sim (de fato) | A API key (UUID) do escritório HSADV — guardada no cofre/credencial, fora do git |
| `Chave-Unidade` | opcional | Seleciona a unidade/filial, quando aplicável |
| `nome_lote` | opcional | Nome do lote de importação (rastreio) |

> No swagger os headers aparecem como `required:false`, mas sem `Chave-Api` a chamada não autentica. A key **não** vai neste repo — fica na credencial do n8n (`AutoJur`) e no cofre da ATOM.

### Validação (read-only, feita em 30/11/2026 → HTTP 200)
```bash
curl -sS 'https://hsadv.autojur.com.br/rest/views/apis-disponiveis' \
  -H "Chave-Api: $AJ_KEY" -H 'accept: application/json'
```

---

## 2. Permissões liberadas para o HSADV

Retorno de `GET /views/apis-disponiveis` (o que esta `Chave-Api` pode fazer):

| Capacidade | Endpoint |
|---|---|
| Pessoa - Inserir / Múltipla | `POST /importador/pessoa` · `/importador/pessoa-multipla` |
| Pasta - Inserir / Múltipla | `POST /importador/pasta` · `/importador/pasta-multipla` |
| Pasta - Atualizar / Múltipla | `PUT /atualizador/pasta` · `/atualizador/pasta-multipla` |
| Tarefa - Inserir / Múltipla | `POST /importador/tarefa` · `/importador/tarefa-multipla` |
| Movimentação - Inserir / Múltipla | `POST /importador/movimentacao` · `/importador/movimentacao-multipla` |
| Informação - Inserir / Múltipla | `POST /importador/informacao` · `/importador/informacao-multipla` |
| Financeiro - Atualizar | `PUT /atualizador/financeiro` |
| GED - Inserir / Download | `POST /ged` · `GET /ged/{uuid}` |
| Consultas do Sistema - Consultar | `GET /views/consultar/{uuid}` |

---

## 3. Catálogo de endpoints (18)

### Importadores (criar registros) — `POST`
| Endpoint | Corpo (DTO) |
|---|---|
| `/importador/pessoa` | `ImportadorPessoa` |
| `/importador/pessoa-multipla` | lista de `ImportadorPessoa` |
| `/importador/pasta` | `ImportadorPasta` |
| `/importador/pasta-multipla` | lista de `ImportadorPasta` |
| `/importador/tarefa` | `ImportadorTarefa` |
| `/importador/tarefa-multipla` | lista de `ImportadorTarefa` |
| `/importador/movimentacao` | `ImportadorMovimentacao` |
| `/importador/movimentacao-multipla` | lista |
| `/importador/informacao` | `ImportadorInformacao` |
| `/importador/informacao-multipla` | lista |

### Atualizadores (editar existentes) — `PUT`
| Endpoint | Corpo |
|---|---|
| `/atualizador/pasta` | `AtualizadorPastaDTO` (chave: `cod_pasta`) |
| `/atualizador/pasta-multipla` | lista |
| `/atualizador/financeiro` | `AtualizadorFinanceiroDTO` (chave: `cod_financeiro`) |

### GED (arquivos)
| Método | Endpoint | Notas |
|---|---|---|
| `POST` | `/ged` | multipart: `arquivo` (file), `registro`, `modulo`, `tipo-documento` (obrigatórios); `nome-arquivo`, `id-migracao` opcionais |
| `GET` | `/ged/{uuid}` | download; aceita `Chave-Api` em header **ou** query |

### Consultas / Informação — `GET`
| Endpoint | Notas |
|---|---|
| `/views/apis-disponiveis` | Lista as capacidades liberadas (seção 2) |
| `/views/consultar/{uuid}` | Executa uma **consulta configurada** no AutoJur; `pagina` (query) pagina o retorno. ⚠️ precisa do **uuid da consulta** (configurado no painel AutoJur) |
| `/informacao/consulta/data-envio` | Filtra por `Data-Envio` (header); `Chave-Api-Usuario-Envio` opcional |

Resposta de importação/atualização: `ResultadoImportacaoDTO`.

---

## 4. Principais DTOs (campos)

> Lista resumida dos campos mais úteis; o swagger tem o conjunto completo. Datas em `date-time`.

**ImportadorPessoa** — `tipo`, `nome`, `nome_fantasia`, `cpf_cnpj`, `rg`, `data_nascimento`, `estado_civil`, `nacionalidade`, `cargo`, `papel_processual`, endereço (`endereco_logradouro/numero/bairro/cidade/estado/cep/complemento`), dados bancários (`banco/agencia/conta/nome_titular/cpf_cnpj_titular`), `ativo`, `linha`.

**ImportadorPasta** — `localizador`, `assunto`, `tipo_pasta`, `materia`, `situacao_pasta`, `cliente_principal` (+`_qualificacao`), `parte_contraria_principal` (+`_qualificacao`), `advogado_empresa`, `responsavel_interno`, `carteira`/`grupo_carteira`, `etapa_pasta`, `numero_processo` (+`_unificado`/`_originario`), `objetos`, `data_recebimento_cliente`, `status`, `ativo`, `linha`.

**ImportadorTarefa** — `tipo_evento`, `evento`, `prazo_interno`, `prazo_final`, `situacao`, `conteudo`, `responsavel`, `publico`, `local`, `tag`, vínculo por `pasta_id`/`pasta`/`subpasta`/`numero_processo` e `pessoa_id`/`cpf_cnpj_pessoa`, `data_inicio_contagem`, `modelo_tarefa`, `migracao_id`.

**ImportadorMovimentacao** — `data`, `movimentacao`, `observacao`, `publico`, `cnj`/`numero_processo`, `pasta`/`subpasta`/`pasta_id`, `migracao_id`.

**ImportadorInformacao** — `conteudo`, `agrupador`, `autor`, `cnj`/`numero_processo`, `vara`/`juizo`/`orgao_julgador`/`uf`, `data_audiencia`, `data_inicio_contagem`, `classificacao_atual`, `eletronica`, `codigo_externo`, `migracao_id`.

**AtualizadorPastaDTO** — `cod_pasta` (chave) + campos editáveis: `assunto`, `etapa_pasta`, `fase_processual`, `instancia`, `foro`, `juizo`, `comarca`/`cidade`/`uf_cidade`, datas (`data_encerramento`, `data_prescricao`, `data_recebimento_cliente`…), `responsavel_interno`, `carteira`, `descricao_pasta`, etc.

**AtualizadorFinanceiroDTO** — `cod_financeiro` (chave), `situacao`, `valor_base`/`valor_pago`/`valor_liquido`/`desconto`/`juros_multa`, `data_vencimento`/`data_transacao`/`data_competencia`/`data_conciliacao`, `plano_contas`, `conta_corrente`, `favorecido`, `cliente`, `centro_custo_*`, `forma_pagamento`, `tag`/`tag_nova`.

---

## 5. Como o Agente de Recepção usa (ligação com o n8n) — ADR 0004

Regra de arquitetura do projeto (**ADR 0004 "Leitura pelo espelho, escrita pelo importador"**):

- **Leitura**: o agente **nunca** chama a API de leitura do AutoJur. Lê só **visões e funções do esquema `recepcao`** (espelho no Supabase, alimentado pela sincronização `AJ · Orquestrador de Sincronização` no n8n Cloud). Ferramentas `consultar_minhas_pastas`, `consultar_horarios_disponiveis`, `verificar_identidade` → leem o **banco**, não esta API.
- **Escrita**: restrita a **duas operações desta API**, com idempotência:
  1. `POST /importador/tarefa` — criar tarefa (ex.: ao transferir/registrar).
  2. `POST /ged` — enviar documento recebido ao GED.
  As ferramentas `registrar_triagem`, `registrar_solicitacao`, `pre_agendar_consulta` escrevem no **banco `recepcao`** (não no AutoJur direto); a equipe confirma depois.
- ⚠️ **Status (Etapa 5, pendente):** essa escrita no AutoJur **ainda não está wirada nos workflows da VPS**. Existe só como teste isolado (`REC · Teste · Escrita no AutoJur`, no n8n Cloud). **Ligar isso é a próxima construção** (inventário §13.3.a). A API que esta referência mapeia é exatamente o que falta conectar.
- **Consultas customizadas** (`/views/consultar/{uuid}`): relatórios sob medida; dependem de uuid configurado no painel AutoJur (ainda não obtidos).

---

## 6. Pendências

- [ ] Obter os **uuids das consultas** configuradas (`/views/consultar/{uuid}`) — só o painel AutoJur lista.
- [ ] Confirmar se o HSADV usa `Chave-Unidade` (múltiplas unidades) e qual valor.
- [ ] Mapear valores válidos de campos de domínio (`tipo_pasta`, `situacao_pasta`, `tipo_evento`, `plano_contas`, etc.) — vêm do cadastro do escritório.
- [ ] Guardar a `Chave-Api` do AutoJur no cofre da ATOM (não versionar).

---

_Contrato salvo em `autojur_hsadv_swagger.json`. Mapeado via `swagger.json` público do tenant em 2026-11-30._
