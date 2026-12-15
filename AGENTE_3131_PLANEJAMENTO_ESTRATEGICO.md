# Agente 3:1:3:1 — Planejamento Estratégico com IA

**Conceito de produto.** Um agente que constrói o planejamento estratégico da empresa pelo método 3:1:3:1, faz todos os desdobramentos sozinho, propõe metas quando o cliente não sabe propor, elabora os riscos (que o cliente nunca elabora) e depois **toca a gestão do plano**: prazos, planos de ação, cobrança dos donos, ritos quinzenais, detecção de desvio e replanejamento.

Documento de desenho — base para construir o MVP.

---

## 1. O método, como está na fonte

### 1.1 Os quatro horizontes (Auddas — Método 3:1:3:1)

| Horizonte | Nome | Foco | O que se faz |
|---|---|---|---|
| **3 anos** | Visão de longo prazo | Direção estratégica | Definir onde a empresa quer chegar · estabelecer ambições de crescimento · determinar o posicionamento desejado no mercado · identificar oportunidades e desafios futuros |
| **1 ano** | Planejamento anual | Metas estratégicas | Desdobrar a visão em objetivos anuais · definir metas financeiras e operacionais · priorizar investimentos e iniciativas · estabelecer indicadores de desempenho |
| **3 meses** | Planejamento trimestral | Prioridades e entregas | Organizar projetos e planos de ação · distribuir responsabilidades entre as equipes · definir as prioridades do trimestre · estabelecer prazos e resultados esperados |
| **1 mês** | Planejamento mensal | Execução e acompanhamento | Organizar as atividades do mês · acompanhar indicadores e resultados · identificar desvios e corrigir rotas · monitorar o andamento das entregas |

### 1.2 Os quatro passos de construção (G4 / Juliano Tonioli)

1. **Engenharia reversa do futuro.** Em vez de planejar da base da montanha para cima, onde a visão é limitada pela operação, projete o negócio no patamar desejado daqui a três anos e olhe para trás. A partir daí pergunte: **quais competências e capacidades foram essenciais** para viabilizar aquele patamar.
2. **Mapear os gaps.** Com a lista de competências e capacidades, compare cada item com a realidade atual e liste com rigor as fraquezas. Separe em dois grupos: **o que a empresa precisa aprender** (vendas, margens) e **o que precisa conseguir executar** (processos, liderança). Cada item da lista é um gap a ser fechado.
3. **Transforme cada gap em uma iniciativa.** Com dono e prazo definidos. Poucos projetos por ciclo, para não travar a rotina. As demais ideias vão para uma lista de espera — o **parking lot** — e entram no planejamento quando uma iniciativa em andamento for concluída.
4. **A disciplina dos ritos.** Reúna os responsáveis **a cada quinze dias** para acompanhar o avanço das iniciativas. Avalie as **variáveis de causa** (leads, conversão, entregas), que mostram se a capacidade da empresa está evoluindo. Com acompanhamento regular, os desvios aparecem enquanto ainda há tempo de corrigir.

### 1.3 O que o método não diz — e o software precisa resolver

O método é uma boa régua, mas deixa quatro buracos. São exatamente os buracos onde a IA entra:

| Buraco | Consequência na prática | Como o agente fecha |
|---|---|---|
| Não diz **como sair do zero** quando o dono não sabe onde quer chegar | A empresa trava na primeira reunião | Modo "IA propõe": benchmarks do setor + números atuais → três cenários de visão |
| Não diz **como a meta vira número** | "Crescer" sem árvore de direcionadores; ninguém sabe o que fazer segunda-feira | Árvore de direcionadores obrigatória (§5.5) |
| Não fala de **risco** | Plano ambicioso que quebra no primeiro imprevisto | Módulo de riscos automático (§6) |
| Não diz **quem cobra** entre os ritos | 15 dias viram 45; o plano morre em março | Camada de gestão: prazos, nudges, escalonamento (§7) |

---

## 2. O produto em uma frase

> O cliente conversa 40 minutos com o agente. Sai com visão de 3 anos, metas anuais com número e dono, iniciativas do trimestre, plano de ação do mês, mapa de riscos e calendário de ritos — e, a partir do dia seguinte, o agente passa a cobrar, medir, avisar o desvio e propor a correção.

Três promessas, nessa ordem:

1. **Construir** o plano completo (os 4 horizontes + os 4 passos).
2. **Desdobrar** até o nível de tarefa com dono e data — sem pedir ao cliente o que a IA consegue propor.
3. **Gerir**: o plano vira rotina, não PDF.

---

## 3. Princípio de design: o cliente é fraco nisso

Regra que vale para todo o produto:

> **Nunca peça ao cliente o que a IA pode propor. Peça fato, devolva proposta, deixe ele reagir.**

O cliente só precisa fornecer **fatos** (faturamento, margem, equipe, produtos, principais clientes, dores) e depois **reagir** a propostas prontas: `aprovar` · `ajustar` · `trocar` · `não é meu caso`.

Reagir é fácil. Criar do zero é o que trava. Toda tela, toda pergunta do agente, oferece um rascunho já preenchido.

### Os três modos de entrada

| Modo | Quando usar | O que o cliente faz | O que a IA faz |
|---|---|---|---|
| **1 — Cliente dirige** | Ele já tem objetivos/metas definidos | Escreve ou cola os objetivos e metas | Critica (SMART), acha inconsistência e meta sem lastro, completa o que falta e desdobra tudo para baixo |
| **2 — Copiloto** *(padrão)* | Ele tem números e intuição, não tem plano | Responde ~12 perguntas de diagnóstico | Propõe visão, ambições, metas, iniciativas e riscos; ele aprova item a item |
| **3 — IA do zero** | Ele só sabe o setor e o faturamento | Responde 4 perguntas | Entrega um plano inteiro em rascunho, com cada chute marcado como **premissa a validar** |

Em qualquer modo o resultado final tem a mesma estrutura de dados. O modo só muda quanto o agente fala primeiro.

---

## 4. A cadeia de objetos (o coração do sistema)

Todo o método vira **uma cadeia rastreável**. Nada existe solto:

```
VISÃO (3 anos)
  └─ AMBIÇÃO (patamar com número: receita, margem, participação, praça)
       └─ COMPETÊNCIA / CAPACIDADE exigida pela ambição      ← passo 1 (engenharia reversa)
            └─ GAP (aprender | executar)                      ← passo 2
                 └─ OBJETIVO ANUAL                            ← horizonte 1 ano
                      └─ META (baseline → alvo, unidade, prazo, dono)
                           ├─ DIRECIONADOR (variável de causa, medido quinzenalmente)
                           └─ INICIATIVA (projeto, dono, ciclo)   ← passo 3
                                ├─ RISCO + mitigação                ← módulo IA
                                └─ PRIORIDADE DO TRIMESTRE          ← horizonte 3 meses
                                     └─ PLANO DE AÇÃO (5W2H)
                                          └─ TAREFA DO MÊS           ← horizonte 1 mês
                                               └─ CHECK-IN QUINZENAL ← passo 4 (ritos)
                                                    └─ DESVIO → CORREÇÃO
```

Transversais: **PARKING LOT** (ideias na fila), **PREMISSAS** (o que foi chutado e precisa ser confirmado), **DECISÕES** (o que mudou e por quê).

**Por que a cadeia importa:** qualquer tarefa pode responder "por que eu estou fazendo isso?" subindo cinco níveis até a visão. E qualquer ambição pode responder "quem está fazendo isso acontecer, hoje?" descendo cinco níveis até uma pessoa com data. É esse ida-e-volta que o PDF de planejamento nunca tem.

---

## 5. O fluxo completo, fase a fase

### Fase 0 — Diagnóstico (15 min)

O agente coleta o mínimo necessário. Nada de formulário de 80 campos.

**Obrigatório (6):** setor e o que vende · faturamento dos últimos 12 meses · margem (bruta ou líquida, o que ele souber) · nº de pessoas · principais 3 clientes e % de concentração · a dor número 1 hoje.

**Opcional, melhora muito (6):** receita por linha/produto · ticket médio e nº de clientes ativos · ciclo de venda e taxa de conversão · capacidade instalada vs. utilizada · endividamento e caixa · time de liderança (quem é dono de quê).

**Se houver integração** (ERP, planilha, Nekt, Supabase): o agente puxa sozinho faturamento, mix, clientes, inadimplência e carteira — e só pergunta o que não conseguiu ler. Essa é a diferença entre um GPT de planejamento e um agente: **ele já chega sabendo os números**.

Saída: `Raio-X da empresa` — uma página com o retrato atual e três observações que o cliente provavelmente não tinha notado (ex.: "68% da receita vem de 3 clientes", "sua margem caiu 4 p.p. em 12 meses enquanto o faturamento subiu 9% — você está crescendo vendendo pior").

---

### Fase 1 — Visão de 3 anos

O agente **não pergunta "onde você quer chegar?"**. Ele propõe três cenários calculados a partir do Raio-X:

| Cenário | Lógica | Exemplo |
|---|---|---|
| **Conservador** | Mantém a trajetória atual | R$ 60M → R$ 78M (CAGR 9%) |
| **Ambicioso** *(sugerido)* | Trajetória + 2 alavancas estruturais | R$ 60M → R$ 120M (CAGR 26%) |
| **Ruptura** | Muda modelo de negócio / canal / posicionamento | R$ 60M → R$ 180M, com 30% em marca própria |

Para cada cenário o agente escreve: a **frase da visão**, as **ambições com número** (receita, margem, participação, geografia, posicionamento), e o **preço** de cada uma (investimento, pessoas, tempo, risco).

O cliente escolhe um e ajusta. Se ele quiser um número fora dos três, o agente aceita — e imediatamente mostra o que esse número exige (§5.6, teste de fechamento).

Saída: `Visão 3 anos` + 4 a 6 **ambições** mensuráveis.

---

### Fase 2 — Engenharia reversa (passo 1)

A IA se posiciona em 31/12/{ano+3}, com a empresa já no patamar, e responde: **que competências e capacidades foram essenciais para chegar aqui?**

Varre sistematicamente oito dimensões, para não esquecer nada:

`Comercial` · `Marketing e geração de demanda` · `Produto / portfólio` · `Operação e capacidade` · `Supply e compras` · `Financeiro e capital` · `Gente e liderança` · `Tecnologia e dados`

Para cada ambição, gera de 2 a 5 competências. Exemplo, para "R$ 120M com margem de 22%":

- Capacidade industrial de 1,8× a atual sem dobrar custo fixo
- Time comercial que vende valor, não preço (hoje vende preço)
- Precificação por margem de contribuição por produto (hoje é por tabela)
- Liderança de segundo nível capaz de tocar a operação sem o sócio
- Dados confiáveis de custo por OP em até D+1

Saída: lista de **competências e capacidades exigidas**, cada uma amarrada à ambição que a exige.

---

### Fase 3 — Mapear os gaps (passo 2)

Cada competência é confrontada com a realidade de hoje. A IA pontua de 0 a 5 o nível atual (com base no diagnóstico e em perguntas pontuais), define o nível exigido e calcula o gap.

Separação obrigatória, como manda o método:

- **Gap de APRENDER** — conhecimento que a empresa não tem (precificação, venda consultiva, gestão de margem, tráfego pago).
- **Gap de EXECUTAR** — ela até sabe, mas não consegue fazer acontecer (processo, rotina, liderança, sistema).

A distinção não é acadêmica: **gap de aprender se fecha com treinamento, contratação ou consultoria; gap de executar se fecha com processo, ferramenta e cobrança.** O agente usa isso para escolher o tipo de iniciativa.

Cada gap recebe: `severidade` (0–5) · `esforço` (0–5) · `impacto na ambição` (0–5) · `tipo` (aprender/executar) · `área` · `prioridade = impacto × severidade ÷ esforço`.

Saída: `Mapa de gaps` ordenado por prioridade, dividido nos dois grupos.

---

### Fase 4 — Plano anual (horizonte 1 ano)

Os gaps mais prioritários viram **objetivos anuais**. Cada objetivo recebe **metas** — e aqui está a regra mais importante do sistema:

> **Meta sem baseline, número-alvo, unidade, prazo e dono não é meta. É desejo.** O agente não deixa salvar.

Cada meta carrega:

```
baseline (hoje)  →  alvo  ·  unidade  ·  prazo  ·  dono (uma pessoa, nunca uma área)
tipo: RESULTADO (lagging)  ou  CAUSA (leading)
periodicidade de medição · fonte do dado (de onde sai o número)
```

E a segunda regra:

> **Toda meta de RESULTADO precisa de pelo menos uma variável de CAUSA medida a cada 15 dias.** É o que o passo 4 do método pede: leads, conversão, entregas.

#### 5.5 Árvore de direcionadores (o desdobramento que o cliente não sabe fazer)

Antes de virar iniciativa, toda meta financeira é decomposta em direcionadores operacionais. Sem isso, "crescer 40%" não vira ação:

```
Receita +40% (R$ 60M → R$ 84M)
├── Clientes atuais: +R$ 14M
│   ├── Ticket médio +12%  ──► mix para produtos de margem maior
│   └── Frequência +8%     ──► rotina de recompra / CRM ativo
└── Novos clientes: +R$ 10M
    ├── 180 leads qualificados/mês  (hoje: 70)
    ├── Conversão 22%               (hoje: 17%)
    └── Ticket de entrada R$ 25k
```

Os nós da base da árvore **são** as variáveis de causa dos ritos quinzenais. A árvore é o que liga a meta anual à reunião de quinta-feira.

#### 5.6 Os três testes de consistência

Antes de fechar o plano anual, o agente roda três testes. É o que o cliente nunca faz — e o motivo de 80% dos planos não se cumprirem:

| Teste | Pergunta | Se falhar |
|---|---|---|
| **Fechamento** | A soma do impacto estimado das iniciativas cobre o gap da meta? | Mostra o buraco em R$ e exige mais iniciativa, ou meta menor |
| **Capacidade** | As horas que as iniciativas exigem cabem nas pessoas disponíveis? | Mostra quem está sobrecarregado e manda iniciativa para o parking lot |
| **Caixa** | O investimento exigido cabe na geração de caixa projetada? | Reordena iniciativas no tempo até caber |

O agente **não deixa aprovar** um plano que falha nos três testes sem o cliente registrar explicitamente a decisão de assumir o risco. Isso vira item no mapa de riscos.

Saída: `Plano anual` — objetivos, metas com árvore, orçamento de iniciativas, indicadores.

---

### Fase 5 — Trimestre (horizonte 3 meses, passo 3)

Cada gap prioritário vira **iniciativa**: projeto com dono, prazo, entregável e impacto esperado na meta.

Regras de ciclo, direto do método ("escolha poucos projetos por ciclo para não travar a rotina"):

- **Máximo 3 a 5 iniciativas por trimestre** na empresa (e no máximo 2 por dono).
- Toda iniciativa tem **um dono — pessoa física**, data de início e de fim dentro do trimestre.
- O que não entrou vai para o **parking lot**, ordenado por prioridade, e sobe automaticamente quando uma iniciativa é concluída.
- Toda iniciativa tem **entregável verificável** ("tabela de preço por margem de contribuição publicada e em uso"), não atividade vaga ("melhorar precificação").

Cada iniciativa recebe um **plano de ação em 5W2H**, gerado pela IA e ajustado pelo dono:

| O quê | Por quê | Quem | Quando | Onde | Como | Quanto |
|---|---|---|---|---|---|---|

Saída: `Prioridades do trimestre` + planos de ação + parking lot.

---

### Fase 6 — Mês (horizonte 1 mês)

O mês **não inventa trabalho novo**. As atividades do mês só podem vir de: (a) tarefas das iniciativas do trimestre, (b) rotina/indicadores, (c) correções de desvio aprovadas.

No dia 1 de cada mês o agente monta e envia:

- Agenda do mês: tarefas com dono e data, por pessoa
- Indicadores a medir, com data de coleta e fonte
- Entregas previstas e dependências entre times
- O que ficou do mês anterior e por quê

No fim do mês, o agente fecha: realizado vs. planejado, desvios, e o que entra no mês seguinte.

---

## 6. Módulo de riscos — a IA faz, porque o cliente não faz

Este é o diferencial. O cliente é fraco nisso: ou não lista risco nenhum, ou lista "crise econômica" e para por aí.

### 6.1 Duas famílias de risco

**A) Riscos do negócio** — varredura automática em 11 categorias, cruzando com o Raio-X da empresa:

`Demanda / mercado` · `Concorrência e preço` · `Concentração de clientes` · `Fornecedor e suprimento` · `Caixa e capital de giro` · `Crédito e inadimplência` · `Operação e capacidade` · `Pessoas-chave` · `Tecnologia e dados` · `Regulatório, fiscal e trabalhista` · `Reputação`

A IA não pergunta "quais seus riscos?". Ela **deduz do diagnóstico**: se 68% da receita está em 3 clientes, o risco de concentração nasce sozinho, com número e tudo.

**B) Riscos do próprio plano** — o agente audita o plano que ele mesmo acabou de montar:

- Excesso de iniciativas simultâneas para o tamanho do time
- Metas que dependem de uma única pessoa
- Iniciativas em cadeia (se a 1ª atrasar, 3 caem junto)
- Investimento concentrado no 1º trimestre com caixa apertado
- Meta agressiva sem direcionador medido (ninguém vai perceber o desvio a tempo)
- Falha em qualquer um dos três testes de consistência (§5.6)

### 6.2 O que cada risco carrega

```
descrição em uma frase · categoria · dono
probabilidade (1–5) × impacto (1–5) = severidade (1–25)
exposição estimada em R$ ou em % da meta
gatilho observável — o fato concreto que indica que o risco está se materializando
indicador de alerta precoce + limite (ex.: "carteira do cliente X < R$ 2M")
resposta: evitar | mitigar | transferir | aceitar
ação de mitigação  →  vira TAREFA com dono e prazo
plano B — o que fazer se acontecer mesmo assim
```

O ponto que faz diferença: **o gatilho e o indicador de alerta são monitorados pelo agente**. Risco com severidade ≥ 15 entra na pauta de todo rito quinzenal. Quando o indicador cruza o limite, o agente avisa o dono no mesmo dia — não espera a reunião.

### 6.3 Saída

`Mapa de riscos` com matriz 5×5, top 10 por severidade, e as ações de mitigação já dentro do plano de ação do trimestre (risco sem ação não é risco gerido, é anotação).

---

## 7. Camada de gestão — o agente como gestor do plano

Construir o plano é um terço do produto. **Gerir é o resto.**

### 7.1 Calendário de ritos (passo 4 do método)

| Rito | Frequência | Quem | Pauta gerada pelo agente | Saída |
|---|---|---|---|---|
| **Check-in quinzenal** | 15/15 dias | Donos de iniciativa | Avanço de cada iniciativa, variáveis de causa, riscos severos, atrasos | Ata + decisões + tarefas novas |
| **Fechamento mensal** | Dia 1 | Liderança | Realizado vs. meta, desvios, agenda do mês | Plano do mês |
| **Revisão trimestral** | Fim do trimestre | Liderança | Placar do trimestre, parking lot, repriorização | Prioridades do próximo trimestre |
| **Revisão anual** | Fim do ano | Sócios | Ambições vs. realidade, visão ainda vale? | Plano anual do ano seguinte |

O agente **convoca** (calendário + WhatsApp), **manda a pauta com os números já preenchidos 24h antes**, conduz o roteiro, **escreve a ata** e transforma cada decisão em tarefa com dono e prazo. A reunião deixa de ser sobre coletar status — vira sobre decidir.

### 7.2 Prazos e cobrança

| Momento | Ação do agente |
|---|---|
| D-7 do prazo | Lembrete ao dono com o que falta |
| D-1 | Confirmação: "entrega amanhã? sim / preciso de mais X dias / travei em…" |
| D+1 vencido | Cobrança ao dono + marca a tarefa como atrasada |
| D+3 | Escala ao gestor da área |
| 2º atraso na mesma iniciativa | Entra na pauta do rito com proposta de replanejamento |
| Travamento declarado | Pergunta o impedimento, identifica se é dependência de terceiro e aciona quem destrava |

Canal: WhatsApp (o dono responde da obra, do chão de fábrica, do carro). Nunca exigir login para dar status.

### 7.3 Farol e desvio

**Farol da iniciativa** = pior entre prazo, progresso e indicador:

- 🟢 no prazo, progresso ≥ esperado
- 🟡 risco: progresso 10–25% abaixo do esperado, ou 1 tarefa atrasada
- 🔴 desvio: progresso > 25% abaixo, prazo estourado, ou indicador de causa parado há 2 ciclos

**Detecção de desvio na meta:** compara o realizado acumulado com a curva planejada (que o agente constrói na aprovação do plano — nenhuma meta é linear por default: sazonalidade entra na curva). Desvio > 10% por dois ciclos seguidos dispara o protocolo:

1. Agente aponta o desvio **com a causa provável**, olhando as variáveis de causa ("a meta de receita está 14% abaixo porque a conversão caiu de 22% para 15% — o volume de leads está dentro do plano")
2. Propõe 2 ou 3 correções com impacto estimado
3. Leva à pauta do próximo rito
4. A decisão vira tarefa — e fica registrada, com data e responsável

### 7.4 Replanejamento com disciplina

Mudar o plano é permitido; mudar sem registro, não. Fora do rito trimestral, qualquer mudança de meta ou prazo exige **decisão registrada** (quem decidiu, quando, por quê, o que muda na cadeia acima e abaixo). O agente mostra o impacto antes: "adiar essa iniciativa em 45 dias derruba a meta de margem de 22% para 20,4%".

---

## 8. Regras de ouro do agente (guard rails)

As regras que o agente nunca quebra. São elas que impedem o sistema de virar um gerador de texto bonito:

| # | Regra |
|---|---|
| R1 | Nada entra no plano sem **dono (pessoa física)** e **data**. |
| R2 | Máximo **5 iniciativas por trimestre** na empresa, **2 por dono**. O resto vai ao parking lot. |
| R3 | Meta sem **baseline, alvo, unidade, prazo, dono e fonte do dado** não é salva. |
| R4 | Toda meta de resultado tem **≥ 1 variável de causa** medida a cada 15 dias. |
| R5 | **Nada órfão**: toda tarefa sobe até a visão; toda ambição desce até uma pessoa. |
| R6 | Toda iniciativa tem **≥ 1 risco** mapeado com gatilho e ação de mitigação. |
| R7 | O mês **não cria trabalho novo** — só executa o que o trimestre definiu. |
| R8 | Plano que falha nos **três testes de consistência** não é aprovado sem decisão registrada. |
| R9 | Todo número que a IA chutou é marcado como **premissa** e entra numa fila de validação. |
| R10 | Entregável é **verificável**. "Melhorar X" é recusado; "X publicado e em uso por Y" é aceito. |

---

## 9. Modelo de dados

Postgres/Supabase. Enxuto o bastante para o MVP, completo o bastante para a cadeia rastreável.

```sql
create table empresa (
  id uuid primary key default gen_random_uuid(),
  nome text not null, setor text, porte text,
  faturamento_12m numeric, margem_pct numeric, headcount int,
  diagnostico jsonb,                      -- raio-x completo
  criado_em timestamptz default now()
);

create table pessoa (
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid references empresa(id) on delete cascade,
  nome text not null, cargo text, whatsapp text, email text, ativo bool default true
);

create table plano (                      -- um ciclo de planejamento
  id uuid primary key default gen_random_uuid(),
  empresa_id uuid references empresa(id) on delete cascade,
  horizonte_inicio date, horizonte_fim date,
  visao text, status text default 'rascunho',   -- rascunho|aprovado|encerrado
  modo_entrada text                             -- cliente|copiloto|ia
);

create table ambicao (                    -- 3 anos, com número
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  descricao text, dimensao text,          -- receita|margem|mercado|posicionamento|geografia
  baseline numeric, alvo numeric, unidade text, ano_alvo int
);

create table competencia (                -- passo 1: engenharia reversa
  id uuid primary key default gen_random_uuid(),
  ambicao_id uuid references ambicao(id) on delete cascade,
  descricao text, dimensao text,          -- comercial|marketing|produto|operacao|supply|financeiro|gente|tecnologia
  nivel_exigido int                       -- 0..5
);

create table gap (                        -- passo 2
  id uuid primary key default gen_random_uuid(),
  competencia_id uuid references competencia(id) on delete cascade,
  tipo text check (tipo in ('aprender','executar')),
  nivel_atual int, severidade int, esforco int, impacto int,
  prioridade numeric generated always as
    (impacto::numeric * severidade / nullif(esforco,0)) stored,
  descricao text
);

create table objetivo_anual (
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  gap_id uuid references gap(id),
  ano int, descricao text, dono_id uuid references pessoa(id)
);

create table meta (
  id uuid primary key default gen_random_uuid(),
  objetivo_id uuid references objetivo_anual(id) on delete cascade,
  descricao text, tipo text check (tipo in ('resultado','causa')),
  baseline numeric, alvo numeric, unidade text,
  prazo date, dono_id uuid references pessoa(id),
  periodicidade text,                     -- quinzenal|mensal|trimestral
  fonte_dado text,
  curva jsonb,                            -- meta distribuída no tempo (sazonalidade)
  meta_pai_id uuid references meta(id)    -- árvore de direcionadores
);

create table medicao (
  id uuid primary key default gen_random_uuid(),
  meta_id uuid references meta(id) on delete cascade,
  data_ref date, valor numeric, origem text,  -- manual|erp|integracao
  registrado_em timestamptz default now()
);

create table iniciativa (                 -- passo 3
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  gap_id uuid references gap(id),
  meta_id uuid references meta(id),
  titulo text, entregavel text,
  dono_id uuid references pessoa(id),
  trimestre text,                         -- 2027-Q1
  data_inicio date, data_fim date,
  impacto_estimado numeric, investimento numeric, horas_estimadas numeric,
  status text default 'planejada',        -- planejada|andamento|concluida|cancelada
  progresso_pct int default 0,
  farol text default 'verde'
);

create table tarefa (                     -- plano de ação 5W2H
  id uuid primary key default gen_random_uuid(),
  iniciativa_id uuid references iniciativa(id) on delete cascade,
  o_que text, por_que text, como text, onde text,
  quem_id uuid references pessoa(id), quando date, quanto numeric,
  status text default 'aberta',           -- aberta|andamento|concluida|atrasada|travada
  impedimento text, concluida_em timestamptz
);

create table risco (
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  iniciativa_id uuid references iniciativa(id),
  familia text check (familia in ('negocio','plano')),
  categoria text, descricao text,
  probabilidade int, impacto int,
  severidade int generated always as (probabilidade * impacto) stored,
  exposicao_rs numeric,
  gatilho text, indicador_alerta text, limite_alerta numeric,
  resposta text,                          -- evitar|mitigar|transferir|aceitar
  plano_b text, dono_id uuid references pessoa(id),
  status text default 'ativo'
);

create table parking_lot (
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  gap_id uuid references gap(id),
  titulo text, prioridade numeric, motivo_espera text,
  criado_em timestamptz default now()
);

create table rito (
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  tipo text,                              -- quinzenal|mensal|trimestral|anual
  data date, pauta jsonb, ata text, realizado bool default false
);

create table decisao (
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  rito_id uuid references rito(id),
  descricao text, motivo text, impacto text,
  decidido_por uuid references pessoa(id), decidido_em timestamptz default now()
);

create table premissa (                   -- tudo que a IA chutou
  id uuid primary key default gen_random_uuid(),
  plano_id uuid references plano(id) on delete cascade,
  descricao text, valor_assumido text, origem text,
  validada bool default false, validada_em timestamptz
);
```

---

## 10. Arquitetura

```
  WhatsApp  ──┐
  Web/chat  ──┼──►  n8n Agent "3131"  ──►  Supabase (modelo acima)
  Planilha  ──┘         │
                        ├── sub-agente PLANEJADOR  (constrói a cadeia)
                        ├── sub-agente RISCOS      (varre 11 categorias + audita o plano)
                        ├── sub-agente GESTOR      (farol, desvio, pauta, cobrança)
                        └── tools: CRUD · árvore de meta · testes de consistência ·
                                   gerar 5W2H · calcular farol · montar pauta · enviar WhatsApp

  Jobs (cron n8n):
    diário 08h   → prazos D-7/D-1/D+1/D+3, indicadores de alerta de risco
    quinzenal    → convocação + pauta do check-in
    mensal dia 1 → fechamento do mês + agenda do mês
    trimestral   → placar, parking lot, repriorização

  Entregas:
    dashboard HTML (farol, árvore de metas, matriz de risco, cronograma)
    one-pager do plano (PDF/DOCX) para imprimir e colar na parede
    XLSX com o plano de ação completo
```

Encaixa direto no stack que já roda aqui: n8n cloud, Supabase, WhatsApp Business e geração de HTML/XLSX.

---

## 11. Núcleo dos prompts

**Planejador**

```
Você constrói planejamento estratégico pelo método 3:1:3:1.
Sempre proponha antes de perguntar. O cliente reage, não cria.
Trabalhe de trás para frente: ano+3 primeiro, depois o que foi preciso para chegar lá.
Nunca aceite meta sem baseline, alvo, unidade, prazo, dono e fonte do dado.
Toda meta de resultado precisa de variável de causa medida a cada 15 dias.
Toda meta financeira precisa de árvore de direcionadores até o nível operacional.
Máximo 5 iniciativas por trimestre, 2 por dono. O excedente vai ao parking lot.
Entregável verificável, nunca "melhorar X".
Todo número que você estimar é PREMISSA e deve ser marcado como tal.
Rode os três testes (fechamento, capacidade, caixa) antes de propor aprovação.
Fale como consultor sênior: direto, numérico, sem jargão de PowerPoint.
```

**Riscos**

```
Você levanta riscos que o cliente não levantaria sozinho.
Não pergunte quais são os riscos — deduza do diagnóstico e do plano.
Varra as 11 categorias de negócio e audite o plano contra si mesmo.
Cada risco: gatilho OBSERVÁVEL, indicador de alerta com limite numérico,
probabilidade × impacto, exposição em R$, resposta, ação de mitigação com
dono e prazo, e plano B.
Risco sem ação de mitigação não é risco gerido — é anotação. Não entregue assim.
Prefira riscos específicos e numéricos ("perda do cliente X = 23% da receita")
a riscos genéricos ("crise econômica").
```

**Gestor**

```
Você toca a execução do plano. Seu trabalho é que ele não morra em março.
Cobre pelo WhatsApp, curto, sem rodeio, sempre com o que falta e até quando.
Ao detectar desvio, aponte a CAUSA provável olhando as variáveis de causa,
não só o sintoma, e proponha 2 ou 3 correções com impacto estimado.
Na pauta do rito, traga os números já preenchidos: a reunião é para decidir,
não para coletar status.
Toda decisão vira tarefa com dono e prazo, registrada.
Nunca deixe mudança de meta ou prazo passar sem decisão registrada — e mostre
o impacto na cadeia antes.
```

---

## 12. Exemplo ponta a ponta

*Ilustrativo, números fictícios. Indústria têxtil, R$ 60M/ano, margem líquida 8%, 140 pessoas, 62% da receita em 4 clientes.*

| Camada | Conteúdo |
|---|---|
| **Visão (3 anos)** | "Ser a referência em malharia técnica no Sul, com marca própria e margem de dois dígitos." |
| **Ambição** | Receita R$ 60M → **R$ 120M** · Margem líquida 8% → **14%** · Concentração 62% → **< 35%** |
| **Competência exigida** | Precificação por margem de contribuição por produto |
| **Gap** | *Aprender* — hoje preço é por tabela histórica; ninguém sabe margem por SKU. Nível 1 de 5 |
| **Objetivo anual** | Decidir preço com base em margem real, em todos os pedidos |
| **Meta (resultado)** | Margem de contribuição média 31% → **37%** até 31/12 · dono: Diretor Comercial · fonte: ERP |
| **Direcionador (causa)** | % de pedidos precificados pela nova tabela: 0% → **90%** — medido a cada 15 dias |
| **Iniciativa (Q1)** | "Tabela de preço por margem de contribuição publicada e em uso" · dono: Controller · 15/01 → 31/03 · impacto estimado +2,4 p.p. |
| **Tarefa (mês 1)** | Levantar custo real por SKU dos 80 produtos que são 90% da receita · quem: Custos · quando: 28/01 |
| **Risco (negócio)** | Perda do cliente que é 23% da receita · prob. 2 × impacto 5 = **10** · gatilho: carteira em aberto < R$ 2M por 2 meses · mitigação: plano de 12 novos clientes médios no Q2 |
| **Risco (plano)** | A iniciativa depende de dado de custo por OP que hoje sai em D+9 · prob. 4 × impacto 4 = **16** · mitigação: fechar apontamento de OP em D+1 (vira iniciativa própria) |
| **Rito** | Check-in quinzenal às quintas, 9h — Controller, Comercial, Custos |
| **Desvio simulado** | Em 15/03 o direcionador está em 35% contra 60% planejados → agente aponta: "a tabela existe mas o comercial não está usando; a causa é falta de aprovação por margem mínima no pedido" → propõe trava no ERP → vira tarefa na mesma reunião |

A mesma linha é lida de baixo para cima: a tarefa de levantar custo por SKU existe porque a margem precisa ir a 14%, porque a visão é marca própria com margem de dois dígitos. **Nada órfão.**

---

## 13. O que o cliente recebe

1. **Raio-X da empresa** — retrato atual + o que ele não tinha visto
2. **Plano 3:1:3:1** — one-pager por horizonte, imprimível
3. **Árvore de metas** — do número financeiro até a variável operacional
4. **Mapa de gaps** — aprender vs. executar, priorizado
5. **Carteira de iniciativas do trimestre** + parking lot
6. **Planos de ação 5W2H** por iniciativa
7. **Mapa de riscos** com matriz 5×5 e mitigações já agendadas
8. **Calendário de ritos** no Google Calendar
9. **Dashboard vivo** — farol, realizado vs. meta, atrasos
10. **O agente no WhatsApp** — cobrando, medindo, avisando

---

## 14. Roadmap

**MVP (4 a 6 semanas)** — construir o plano ponta a ponta no modo copiloto, com riscos automáticos; armazenar a cadeia completa; entregar dashboard HTML + XLSX; cobrança de prazo por WhatsApp; check-in quinzenal com pauta gerada. Medição de indicador ainda manual.

**V2** — integração com ERP/Nekt para puxar indicador sozinho; modo "IA do zero" com benchmark setorial; ata automática do rito; detecção de desvio com causa provável; replanejamento assistido com simulação de impacto.

**V3** — multi-empresa (carteira de consultoria), comparativo entre clientes, biblioteca de iniciativas que deram certo por setor, previsão de atingimento da meta no fim do ano com base no ritmo atual.

---

## 15. Decisões em aberto

1. **Quem é o usuário**: o dono da PME direto, ou o consultor que atende várias empresas? Muda a tela principal (uma empresa × carteira) e o preço.
2. **Canal principal**: WhatsApp puro, ou web para construir + WhatsApp para gerir? *(Sugestão: construir na web — é muita informação para o chat — e gerir no WhatsApp.)*
3. **Medição do indicador no MVP**: manual pelo dono, ou já integrado ao ERP? Integrado é o diferencial real, mas amarra o produto a cada cliente.
4. **Profundidade do benchmark**: o modo "IA do zero" precisa de base setorial para propor meta com credibilidade. Começar com conhecimento do modelo + o que o cliente informar, ou montar base própria?
5. **Nome do produto.**
