# Plano 08 — Backend completo do agente de recepção HSADV (com auditoria e testes)

> Situação: aprovado pelo Lucas em 11/12/2026, em execução.

## Contexto

O agente de recepção já existe na VPS `n8n.hsadv.cloud`: o `REC · Agente · Núcleo`, 8 ferramentas e o banco `recepcao`. Faltam o canal WhatsApp (Evolution), a entrega ao AutoJur, a memória entre conversas, a cadência, a rede de segurança e as rotinas de operação. Este plano fecha os itens da lista (doc 07), **só backend**. A interface fica para depois.

Decisões do Lucas nesta conversa:
- Item 58 (política de privacidade) sai da lista.
- Item 62 (limpar o Chatwoot) é feito já, como primeiro passo.
- Teto de gasto próprio: **R$ 50 por mês**. O teto de R$ 500 da especificação continua valendo por baixo.
- Áudio: **pedir para escrever**. O áudio fica guardado e vai anexado à tarefa.
- O Lucas mandou chaves do Supabase do cliente. Veja o passo E0.3.
- O banco do cliente tem outros sistemas do Dr. Fábio (espelho do AutoJur, conteúdo). Tudo o que a ATOM cria fica separado e identificado, sem quebrar nada. Veja a E1.

Andamento (11/12):
- E0.1 feita: backup em `hsadv/n8n/backup-chatwoot/` (sem segredos), 3 desativados, 6 arquivados, webhook antigo devolve 404.
- E0.2 feita: a credencial `Evolution API - HSADV` foi criada na VPS (id `crFgdsmhFOYX1gUY`) e a conexão está `open`. A VPS já tinha `AutoJur API - Integracao n8n`, que é reaproveitada.
- A credencial `Chatwoot - Assistente` foi mantida: os 6 workflows arquivados ainda a citam. Só é apagada com a sua ordem.

Fatos lidos nos workflows e nas migrações:
- O Núcleo já tem teto: compara a soma de `recepcao.turno.custo_estimado_brl` do mês com `teto_mensal_brl` da especificação e, ao atingir, não chama o modelo (`pular = 'teto'`).
- O Núcleo junta o `conteudo` de todas as mensagens no texto da pessoa, qualquer que seja a `origem`. Por isso a memória **não pode** entrar como mensagem: o modelo a leria como fala do cliente. A memória precisa de um campo próprio no contexto do turno, e isso muda o Núcleo (pedido ao Dr. Fábio, E9).
- O contexto do turno já tem `midias_recebidas`. Basta gravar `midia_externa` na mensagem para o agente enxergar o arquivo.
- A conferência de identidade lê `data_nascimento` de `recepcao.v_pessoa_interna`, que vem do espelho do AutoJur (definição atual na migração 0006). Ela exige também a TAG "Agente IA Autorizado" na pessoa.
- O `REC · Ficha · Caixa` já gera, com o Claude, a ficha da conversa transferida (protocolo, motivo, prioridade). Só o último nó posta no Chatwoot. Dá para reaproveitar trocando esse nó.
- `REC · Teste · Conversa` (prefixo `teste-`) e `REC · Teste · Limpeza` já existem e servem de base para os testes.
- Workflows ligados ao Chatwoot:
  - ativos: `Entrada · Caixa`, `Envio · Caixa`, `Ficha · Caixa`;
  - inativos: `Teste · Caixa`, `Diagnóstico · Chatwoot`, `Diagnóstico · Assinatura`;
  - nenhum outro workflow os chama, fora a Entrada, que chama Envio e Ficha.

## Regras que valem para tudo

- Workflows novos levam o prefixo `ATOM · REC ·`. Os 21 `REC ·` gerados não são editados.
- Toda versão é exportada para `hsadv/n8n/atom/`.
- Segredos ficam só no cofre da ATOM e nas credenciais do n8n, nunca no repositório:
  - chave da Evolution;
  - chave do AutoJur;
  - chaves do Supabase;
  - chaves do n8n.
- Antes de cada commit, uma varredura procura as chaves conhecidas e os prefixos `sb_secret`, `eyJhbGci` e `apikey`.
- Teste de escrita no AutoJur só com o cliente fictício "TESTE ASSISTENTE VIRTUAL", porque tarefa criada pela API não se apaga.
- Até a abertura gradual, só respondem os números da lista de teste.

---

## E0 — Preparação

**E0.1 · Limpar o Chatwoot (item 62, agora).**
1. Exportar a versão atual dos 6 workflows para `hsadv/n8n/backup-chatwoot/`.
2. Desativar `Entrada · Caixa`, `Envio · Caixa` e `Ficha · Caixa` (`POST /workflows/{id}/deactivate`).
3. Arquivar os 6.
4. A credencial `Chatwoot - Assistente` só é apagada depois de a busca confirmar que nenhum workflow a usa.
5. Registrar a remoção do bloco `caixa` da especificação no pacote do Dr. Fábio (E9).

Auditoria: listar pela API; nenhum workflow ativo pode citar "chatwoot" ou a credencial.
Teste: um POST no webhook antigo da Caixa devolve 404.

**E0.2 · Credenciais na VPS (itens 31 e 7)**, criadas pela API:
- `Evolution API - HSADV`, cabeçalho `apikey`;
- `AutoJur API - Recepção`, cabeçalho `Chave-Api`.

Auditoria: `GET /credentials` mostra só nome e tipo.
Teste: chamar `connectionState` e `views/apis-disponiveis`.

**E0.3 · Acesso ao banco para criar tabelas: tudo pela API do n8n, sem acesso ao Supabase.** Decisão do Lucas: a responsabilidade é da ATOM.
- Criar `ATOM · Banco · Scripts` no n8n Cloud pela API, no molde do `REC · Banco · Scripts`:
  - um nó "Aplicar" e um nó "Conferir" por migração, com o SQL fixo tirado de `hsadv/db/atom_rec/`;
  - credencial `Postgres - Espelho AutoJur`, a mesma que aplicou as migrações 0001 a 0012.
- A API pública do n8n não dispara gatilho manual. Por isso o gatilho é um webhook com segredo no cabeçalho (credencial própria):
  1. o workflow fica desligado;
  2. é ligado só para rodar uma migração;
  3. a resposta é o resultado do "Conferir";
  4. é desligado logo em seguida;
  5. o nó aplicado é desativado.
- Não é console livre: só roda SQL revisado e versionado no repositório.
- Auditorias de leitura: `ATOM · REC · Auditoria` na VPS, com webhook protegido por segredo e só as consultas fixas de `hsadv/db/auditoria.sql`, pela credencial do agente (sem `delete`).
- As chaves do Supabase (`sb_publishable`, `sb_secret`) não são usadas: a migração 0004 tirou do `service_role` o acesso ao esquema `recepcao`. As duas ficaram expostas; recomendar a troca ao Dr. Fábio. Não guardo nenhuma delas.

**E0.4 · Você me passa** (itens 1 a 6):
- números de teste;
- número de alertas;
- HTTPS da Evolution;
- tabela de nascimentos;
- códigos de pasta e cliente;
- nome do tipo de pasta "prospecção".

**E0.5 · Conferências de leitura:**
- formato real do `messages.upsert` da Evolution 2.3.7 (telefone, `@lid`, `fromMe`, mídia);
- se o evento `presence.update` chega;
- valores de `tipo_pasta`, `situacao_pasta` e evento de tarefa no espelho;
- por que a VPS guarda zero execuções.

---

## E1 — Banco: separar o que é da ATOM sem tocar no que já existe

### O que tem hoje no banco do cliente

Levantado no SQL dos 97 workflows das duas instâncias. É um único Postgres (Supabase), usado por três projetos:

| Esquema | De quem é | Quem usa | O que faz |
|---|---|---|---|
| `raw`, `sync`, `esp` | Espelho do AutoJur (Dr. Fábio) | 40 workflows `AJ ·` no Cloud: Orquestrador de Sincronização, Radar de Prazos, Baixas no Tribunal, Portal, Intimações, Avisos de Prazo, Conferência Diária, Vigia | Cópia do AutoJur, fila, limites, marcas, menus, alertas. É o coração do sistema do escritório |
| `briefing` | Conteúdo jurídico (Dr. Fábio) | `AJ · Briefing Jurídico`, `Rascunhos` e `Conteúdo para Redes` | Notícias e posts |
| `recepcao` | Agente de recepção (Dr. Fábio, projeto REC) | 13 workflows `REC ·` na VPS | Visões sobre o espelho, conversas, protocolos, verificação |
| `extensions`, `auth`, `storage`... | Supabase | — | `pgcrypto` em `extensions` |

Credenciais:
- `Postgres - Espelho AutoJur` (Cloud) é a dona do banco. É usada por 42 workflows e pelo `REC · Banco · Scripts`, que aplicou as migrações 0001 a 0012.
- `Postgres - Agente de Recepção` (VPS) é o usuário `recepcao_agente`, que só lê e grava, sem apagar.
- O Cloud já tem `AJ · Console SQL (diagnóstico)` e `AJ · SQL Avulso`, do Dr. Fábio. Não usamos.

As migrações já escritas (`hsadv/db/atom_0001..0004`) punham tabelas dentro de `recepcao` e acrescentavam colunas nas tabelas do Dr. Fábio. **Isso muda:**

### Regras de separação

1. **Esquema próprio: `atom_rec`.** Tudo o que a ATOM cria fica nele:
   - tabelas, funções e o registro de migrações `atom_rec.migracao`;
   - todo objeto com comentário começando por `ATOM ·`.
   - Para saber o que é nosso: `select * from atom_rec.migracao`, mais a lista do esquema.
2. **Nenhum `ALTER`, `DROP` ou `CREATE` em `raw`, `sync`, `esp`, `briefing` ou `recepcao`.**
   - Colunas de controle (despacho, digitando, transferência) viram tabelas laterais em `atom_rec`, ligadas pelo id do registro dele.
   - Exceção única e declarada: a data de nascimento (ponto 6).
3. **Sem amarra que trave o Dr. Fábio:**
   - nenhuma chave estrangeira apontando para tabela dele (um `truncate` ou mudança dele não quebra por nossa causa);
   - nenhuma visão nossa lendo tabela dele, porque visão cria dependência e faria a migração dele falhar ao mudar uma coluna.
   - A ficha do contato vira função (`atom_rec.ficha_contato(contato)`). Função não prende coluna.
   - Órfãos são achados pela auditoria.
4. **Escrita nas tabelas dele só onde o desenho dele já prevê**, com os valores que ele definiu:
   - `solicitacao.situacao` e `.tarefa_autojur`;
   - `documento.situacao`, `.ged_externo` e `.tarefa_autojur`;
   - `pre_agendamento.situacao` e `.tarefa_autojur`;
   - `sessao.atribuida_a_humano`;
   - e as mensagens e sessões, pelo mesmo SQL da `Entrada · Caixa` dele.
   - Os despachos só pegam conversas `wa-...`, então nada antigo, de teste ou do Chatwoot é tocado.
   - A anonimização LGPD das tabelas `recepcao` fica com ele ("rotina própria, com o dono do esquema"). A nossa rotina só anonimiza `atom_rec`.
5. **Acesso:**
   - papel novo `atom_rec_escrita` (select, insert e update em `atom_rec`, sem delete);
   - `grant atom_rec_escrita to recepcao_agente`, porque o n8n da VPS já conecta com esse usuário e não temos o endereço do banco para criar outra credencial;
   - é só um acréscimo e se desfaz com um `revoke`;
   - `anon`, `authenticated` e `service_role` sem nada em `atom_rec`.
6. **Exceção da data de nascimento:**
   - `atom_rec.nascimento_complementar`, que só o dono lê;
   - `recepcao.v_pessoa_interna` recriada igual à da 0006, com só a coluna `data_nascimento` trocada por `coalesce(espelho, atom_rec.nascimento_complementar)` e um `left join`. O diff já foi conferido e tem 2 linhas.
   - Se o Dr. Fábio rodar a 0006 de novo, a visão volta ao original sem erro.
   - O desfazer é guardado pronto.
   - Ele é avisado antes (E9).
7. **Proteção contra travar o espelho:** toda migração roda numa transação com `set local lock_timeout = '5s'` e `set local statement_timeout = '60s'`. Se algo segurar uma trava, a migração desiste em vez de bloquear a sincronização.

### Passos

| Passo | O que faz | Itens |
|---|---|---|
| E1.0 · Inventário (só leitura) | Consulta fixa no catálogo, só nomes e números: esquemas e donos; tabelas com tamanho e linhas estimadas; papéis e quem pertence a quem; extensões; gatilhos de evento (reagiriam ao nosso `create`); publicações do Realtime "para todas as tabelas" (passariam a publicar as nossas); jobs do `pg_cron`; conexões por usuário; objetos já chamados `atom*`. Resultado em `hsadv/docs/11-inventario-banco.md` | — |
| E1.1 · Impressão digital "antes" | Hash da definição de todo objeto fora de `atom_rec` (colunas, visões, funções, privilégios), por esquema | — |
| atom_rec 0001 · Base | Esquema, `migracao`, papel `atom_rec_escrita`, grant ao `recepcao_agente`, `config` (agente ligado, teto R$ 50, alerta R$ 40, janela 10 s, espera 45 s, limite por hora, tamanho e tipos, retomada e lembrete desligados, número de alertas), `numero_liberado`, `contato` (wa-hash ↔ telefone, por `atom_rec.contato_id()`), `envio`, `evento`, `sessao_canal` (digitando até) | 8, 9, 15, 17, 19, 48 |
| atom_rec 0002 · Memória | `memoria_sessao` (resumo e custo) e a função `ficha_contato(contato)`, que devolve jsonb sem CPF, nascimento, telefone ou texto livre | 23, 24 |
| atom_rec 0003 · Despacho | `despacho` (origem: solicitação, documento, triagem, pré-agendamento ou transferência; id do registro; situação; ids do AutoJur; token do link; tentativas; erro; trava), com unicidade por origem e registro | 32–38 |
| atom_rec 0004 · Nascimento | `nascimento_complementar` e a troca da visão (ponto 6) | 39, 40 |
| E1.2 · Impressão digital "depois" | Repete a E1.1. Tem de ser **idêntica**, menos as exceções declaradas: a visão `v_pessoa_interna` e o papel `recepcao_agente` com `atom_rec_escrita` | — |

Arquivos:
- `hsadv/db/atom_rec/NNNN_*.sql`, cada um com `NNNN_conferir.sql` e `NNNN_desfazer.sql`;
- `hsadv/db/atom_rec/inventario.sql` e `impressao_digital.sql`.
- Os quatro `hsadv/db/atom_000N_*` atuais, ainda não commitados, são reescritos nesse formato.

Ensaio antes do banco real: cada migração e seu desfazer rodam num Postgres local descartável, com as migrações 0001 a 0012 do Dr. Fábio e esquemas mínimos de `raw` e `sync`. Aplicar, conferir, desfazer e aplicar de novo.

Teste depois de aplicado:
- o `recepcao_agente` lê e grava em `atom_rec` e não apaga;
- não lê `nascimento_complementar`;
- os workflows `REC ·` e `AJ ·` continuam rodando;
- as próximas execuções do Orquestrador de Sincronização e do Radar de Prazos terminam sem erro, conferidas pela API do n8n Cloud.

Desfazer completo (fica pronto, só roda com ordem sua):
1. `drop schema atom_rec cascade`;
2. recriar a `v_pessoa_interna` da 0006;
3. `revoke atom_rec_escrita from recepcao_agente`;
4. `drop role atom_rec_escrita`.

**Carga da tabela de nascimentos (39):**
1. Você manda a planilha.
2. Confiro colunas e formatos localmente, sem subir ao repositório.
3. Carrego por um nó de carga no `ATOM · Banco · Scripts`, que recebe os dados na execução e não deixa nada salvo no workflow, casando por código da pessoa ou CPF.
4. Relatório só com números: linhas, casadas, sem par, datas inválidas.

---

## E2 — Canal WhatsApp

| Workflow | O que faz | Itens |
|---|---|---|
| `ATOM · REC · Entrada · WhatsApp` | Webhook `POST /rec-whatsapp` com segredo. Passos: 1) confere o segredo; 2) descarta grupo, status, reação, figurinha, localização, contato e apagada; 3) resolve `@lid` para telefone; 4) `fromMe`: se o id não está em `atom_rec.envio` é humano (marca `atribuida_a_humano`), e os comandos `#pausar` e `#agente` do celular do escritório pausam ou devolvem; 5) checa o interruptor e a lista liberada; 6) grava sessão e mensagem com o SQL do `REC · Entrada · Caixa` (`conversa_externa = wa-<número>`, `midia_externa`), deduplicando pelo id da Evolution; 7) limite por hora; 8) teto de R$ 50; 9) cadência (E3); 10) chama o Núcleo; 11) chama o Envio | 7–15, 28, 48 |
| `ATOM · REC · Envio · WhatsApp` | Subworkflow: presença "digitando…", quebra em até 3 partes, `sendText`, grava cada id em `atom_rec.envio`, 3 tentativas com espera e, se falhar, chama o Vigia. Em **modo ensaio** não chama a Evolution e grava `situacao = ensaio` | 17, 20 |
| `ATOM · REC · Conexão` | A cada 5 min consulta `connectionState` e recebe `CONNECTION_UPDATE`; se cair, avisa o número de alertas uma vez por queda | 16 |

Teto (48): antes do Núcleo, soma o custo do mês.
- Em R$ 40, alerta.
- Em R$ 50, não chama o modelo, manda a mensagem padrão "um atendente vai continuar", marca a conversa com humano e alerta.

Recomendo também pôr um limite mensal no console da Anthropic (feito por você, em dólar).

---

## E3 — Cadência

- **Janela (18).** Mesma lógica do `REC · Entrada · Caixa`: espera 10 s, "mensagem mais nova?" (só a última execução segue), trava da sessão e nova rodada para as pendentes.
- **Digitando (19).** Se a E0.5 confirmar o `presence.update`, ele grava `digitando_ate` em `atom_rec.sessao_canal`. A espera se repete enquanto o cliente digita, até 45 s no total. Se o evento não chegar, fica só a janela.
- **Resposta (20).** Presença "digitando…" proporcional ao tamanho, com teto de 6 s, e partes com pausa curta.
- **Retomada e lembrete (21, 22).** `ATOM · REC · Cadência`, de hora em hora:
  - retomada única em triagem parada há 4 h, só em conversa que o cliente começou;
  - lembrete às 18 h da véspera de atendimento confirmado.
  - Os dois nascem **desligados** em `atom_rec.config`, até o aval do Dr. Fábio (56).

---

## E4 — Memória

- `ATOM · REC · Memória · Resumo` (a cada 15 min):
  1. pega as sessões encerradas sem resumo;
  2. monta o pedido como o `REC · Ficha · Caixa` (nós "Montar o pedido", "Anthropic · Ficha", "Interpretar");
  3. gera um resumo de 2 a 4 linhas, com instrução de não incluir CPF, datas, valores ou dados de saúde;
  4. grava em `atom_rec.memoria_sessao` com o custo (24).
- A ficha do contato é a função `atom_rec.ficha_contato()`, montada só com dados já protocolados (23).
- Entrega ao modelo (25): pedido ao Dr. Fábio (E9).
  - "Carregar sessão" lê a ficha quando a sessão é nova.
  - "Montar o turno" põe a ficha num bloco `<memoria_do_contato>` dentro do contexto do turno, que já é uma mensagem de sistema.
  - A ATOM entrega o trecho de código pronto. Até lá, a ficha já é usada na transferência e nas tarefas.
- Conversa longa demais (26): o resumo diário avisa quando `historico_modelo` passar de 150 mil caracteres. A compactação da API fica para quando aparecer o primeiro caso.
- Guarda LGPD (27): `ATOM · REC · Guarda`, diário.
  - Lê os prazos do bloco `retencao` da especificação.
  - Anonimiza por `update`: apaga o conteúdo das mensagens e o `historico_modelo` das sessões vencidas e mantém os números.
  - Arquivos vencidos são apagados na Evolution.

---

## E5 — Arquivos e áudio

- Áudio (29): a entrada grava a mídia com `origem = midia` e põe o texto "[o cliente enviou um áudio]".
  - Quando chega áudio, o Envio responde com a frase fixa "não consigo ouvir áudios por aqui, pode escrever?".
  - O áudio vai anexado à próxima tarefa do contato.
- Limites (30):
  - até 16 MB;
  - aceitos: PDF, imagem, Word, Excel e áudio;
  - fora disso, a frase fixa "esse tipo de arquivo não consigo receber".

---

## E6 — Entrega ao AutoJur

Padrão de `REC · Teste · Escrita no AutoJur`:
- TAG `Recepção Virtual`;
- `migracao_id` = protocolo + sufixo (o AutoJur recusa repetição);
- `nome_lote` no cabeçalho;
- GED com `modulo=TAREFA`.

Cada despacho roda a cada 5 min, pega só o que está em `registrada`/`recebido`, marca `tarefa_criada`/`enviado_ged` com o id do AutoJur e, se falhar, marca `falha` e tenta de novo no ciclo seguinte (38).

| Workflow | Itens | Para quem |
|---|---|---|
| `Despacho · Tarefas` | 32 | Com pasta: o responsável da pasta. Sem pasta: Cristiane Schramm |
| `Despacho · Documentos` | 33 | Tarefa "Análise de Documentos" + `getBase64FromMediaMessage` + `POST /ged` |
| `Despacho · Prospecção` | 34, 35 | Procura o telefone no espelho; se não achar, cria pessoa, pasta de prospecção e tarefa para a Cristiane com o relato e os anexos |
| `Despacho · Agendamento` + webhook `GET /rec-agendamento?t=<token>` | 36 | Tarefa "Confirmar pré-agendamento" com links. Confirmar: compromisso na agenda do advogado (sala de reuniões) e WhatsApp ao cliente. Recusar: cancela e a remarcação fica com a Cristiane |
| `Transferência` (substitui o `Ficha · Caixa`) | 37 | Gera a ficha com o mesmo pedido ao Claude, cria tarefa para a Cristiane com protocolo, motivo e prioridade, e avisa o número de alertas |

---

## E7 — Identidade e processo

- 39 e 40 estão na E1.
- Pasta ligada ao cliente (41): se a tabela do item 5 vier, ela entra em `atom_rec.pasta_cliente_complementar`; ajustar a `v_pasta` do Dr. Fábio vira uma segunda exceção, que só faço com o aval dele. Se não vier, aguarda o suporte do AutoJur.
- Movimentações (42, 43): consulta no painel do AutoJur, cadastro em `sync.consulta`, visão `v_movimentacao`, e ferramenta pedida ao Dr. Fábio. Depende de terceiros e fica por último.

---

## E8 — Segurança e operação

- `ATOM · REC · Vigia` (44), errorTrigger:
  1. alerta o número interno;
  2. marca a conversa como com humano;
  3. manda a mensagem padrão.
  - Fica como `errorWorkflow` de todos os ATOM. Nos gerados, entra no pedido ao Dr. Fábio.
- Tempo máximo (45): já está em 600 s no Núcleo. Os ATOM ganham 120 s.
- Execuções (46): ligar a gravação de execuções com erro na VPS e guardar as bem-sucedidas por 7 dias. Configuração de instância: confirmo com você antes.
- Cloud (47): apontar o `AJ · Vigia da Sincronização` nos 3 workflows que estão sem.
- Resumo diário (49): `ATOM · REC · Resumo diário`, às 18 h, para o número de alertas:
  - conversas, transferências, tarefas criadas e falhas;
  - custo do mês e % do teto;
  - erros e conversas longas.
- Trocar a chave da Evolution (50), depois do HTTPS.

## E9 — Pacote para o Dr. Fábio (51–57)

Um documento `hsadv/docs/09-pedidos-especificacao.md` com cada mudança e o trecho pronto:
- dúvida ou necessidade, e consulta cobrada;
- fala do pré-agendamento e da sala de reuniões;
- agendamento para cliente;
- texto sobre arquivo e áudio;
- bloco `<memoria_do_contato>`;
- aval para retomada e lembrete;
- registro das mudanças: Evolution sem Chatwoot, criação de pessoa e pasta, Vigia e tempo máximo no gerador.

---

## Auditoria (contínua)

1. **Código.** Cada workflow novo é exportado e revisado antes de ativar:
   - nada de chave no JSON;
   - toda consulta parametrizada;
   - nenhum `delete`;
   - `errorWorkflow` apontado.
   - Varredura de segredos antes de cada commit.
2. **Banco.** `hsadv/db/auditoria.sql` tem consultas fixas, só leitura, rodadas ao fim de cada etapa:
   - mensagens sem sessão;
   - duplicadas;
   - pedidos parados em `registrada` há mais de 15 min;
   - `falha` sem nova tentativa;
   - pré-agendamentos sobrepostos;
   - custo do mês;
   - números fora da lista com sessão aberta (tem de ser 0);
   - resumo com padrão de CPF ou data (tem de ser 0).
3. **AutoJur.** Toda tarefa com TAG `Recepção Virtual` precisa ter par no banco (`tarefa_autojur`), e vice-versa.
4. **Separação.** Ao fim de cada etapa:
   - a impressão digital dos esquemas `raw`, `sync`, `esp`, `briefing` e `recepcao` tem de ser igual à de antes, menos as exceções declaradas;
   - nenhum objeto da ATOM pode existir fora de `atom_rec`;
   - as execuções com erro dos workflows `AJ ·` e `REC ·` nas 24 h seguintes são comparadas com as 24 h anteriores.
4. **Relatório.** `hsadv/docs/10-auditoria-AAAAMMDD.md` a cada etapa, só com números.

## Testes

`ATOM · REC · Teste · Simulador` manda à Entrada cargas no formato da Evolution, com cabeçalho de ensaio. O Envio não manda nada ao WhatsApp. `hsadv/testes/casos/*.json` traz cada caso com o resultado esperado; `hsadv/testes/rodar.py` dispara os casos e confere o banco pelo webhook do `ATOM · REC · Auditoria`. Os testes de AutoJur usam o cliente fictício. No fim, a mesma bateria roda pelo WhatsApp real com os números de teste.

| # | Caso | Esperado |
|---|---|---|
| T01 | Número fora da lista | Nada gravado, nada enviado |
| T02 | Grupo, status, reação | Descartados |
| T03 | Mesma mensagem 2× | 1 registro |
| T04 | 3 mensagens em 4 s | 1 resposta |
| T05 | Cliente digitando (real) | Espera estendida, até 45 s |
| T06 | Resposta do celular do escritório; depois `#agente` | Agente cala; depois volta |
| T07 | Interruptor desligado | Nada responde |
| T08 | Teto em R$ 0,01 (ensaio) | Mensagem padrão + alerta + conversa com humano |
| T09 | 30 mensagens em 1 h | Corta no limite e alerta |
| T10 | Áudio | Pede para escrever; áudio anexado depois |
| T11 | Arquivo de 20 MB / tipo proibido | Frase fixa, nada no GED |
| T12 | Conversa 1 com triagem; encerra; conversa 2 | Resumo gravado; ficha mostra o protocolo (no modelo, depois da E9) |
| T13 | Pedido de cliente com pasta (2 ciclos) | 1 tarefa para o responsável da pasta |
| T14 | Documento | Tarefa + arquivo no GED, 1 vez |
| T15 | Não cliente com necessidade; repetir com o mesmo telefone | Pessoa, pasta e tarefa da Cristiane; sem duplicar |
| T16 | Pré-agendamento: Confirmar e Recusar | Compromisso + WhatsApp / cancelado |
| T17 | Transferência | Tarefa com ficha + alerta |
| T18 | Identidade com a tabela: certo, errado, 3 erros | confere / nao_confere / bloqueio |
| T19 | Erro forçado | Vigia: alerta + mensagem padrão |
| T20 | Desconectar a Evolution | Alerta 1 vez |
| T21 | Sessão vencida (dado de teste) | Conteúdo anonimizado, números mantidos |
| T22 | 18 h | Resumo diário chega |

Critério para abrir: T01 a T22 passando, auditoria zerada e 3 dias de uso só com os números de teste sem falha.

## Ordem de execução

1. E0.1, a limpeza do Chatwoot, já.
2. E0.2 e E0.5, as leituras.
3. E1 pelo `ATOM · Banco · Scripts`:
   1. inventário e impressão digital "antes";
   2. ensaio local;
   3. 0001 a 0003;
   4. impressão "depois";
   5. 0004 (nascimento) só depois de avisar o Dr. Fábio.
4. E2 com E3, depois E8 (Vigia, para tudo nascer protegido).
5. E6, depois E4 e E5.
6. E7 quando a tabela chegar.
7. E9 em paralelo desde o início.
8. Bateria completa e abertura gradual.

## Riscos

- Evolution não é oficial: há risco de bloqueio do número. Mitigação: só responder, volume baixo, retomada desligada.
- O servidor ainda está em HTTP: o webhook não é ligado antes do HTTPS.
- A memória só chega ao modelo depois da mudança no Núcleo (E9).
- Tarefa criada no AutoJur não se apaga: testes só com o fictício.
- Chaves do Supabase expostas: trocar.
