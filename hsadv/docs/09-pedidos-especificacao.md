# 09 · Pedidos ao Dr. Fábio (especificação e workflows REC)

Versão 0.2, de 14/12/2026 (plano 08c: itens 3 e 4 feitos pela ATOM no Núcleo, com autorização do Lucas; itens 11 e 12 novos).
Versão 0.1, de 11/12/2026. Plano 08, etapa E9 (itens 51 a 57) e o que apareceu durante a construção.

O canal WhatsApp da ATOM foi montado **sem editar** os workflows `REC ·` nem a especificação. **Exceção desde 14/12/2026:** o `REC · Agente · Núcleo` recebeu mudanças da ATOM (caminho B, autorizado pelo Lucas), descritas no item 3. Tudo o que a ATOM criou fica:
- nos workflows `ATOM · REC ·` da VPS;
- no esquema `atom_rec` do banco.

Este documento lista o que depende do Dr. Fábio, em ordem de prioridade. Cada item traz o motivo, a mudança proposta e o trecho pronto quando há código.

## Resumo

| # | Pedido | Onde | Bloqueia |
|---|---|---|---|
| 1 | Trocar as chaves do Supabase que foram expostas | Supabase | Segurança (fazer já) |
| 2 | Aval da migração `atom_rec` 0004 (data de nascimento complementar) | Banco, visão `recepcao.v_pessoa_interna` | Verificação de identidade de quem não tem nascimento no AutoJur |
| 3 | ~~Preencher `midias_recebidas` no Núcleo~~ **Feito pela ATOM em 14/12** (com memória e andamento) | `REC · Agente · Núcleo` | Saber e manter: se o Núcleo for gerado de novo, as mudanças somem |
| 4 | ~~Bloco `<memoria_do_contato>`~~ **Substituído em 14/12** pelo texto original das conversas anteriores (item 3) | `REC · Agente · Núcleo` | — |
| 5 | Vigia e tempo máximo no gerador dos `REC ·` | Gerador dos workflows | Erro no Núcleo sem alerta interno |
| 6 | Registro das mudanças de canal e de entrega | Especificação e documentação | — |
| 7 | Textos e regras (itens 51 a 54) | Prompt e especificação | Qualidade das respostas |
| 8 | Aval para retomada e lembrete (item 56) | `atom_rec.config` | Cadência (nasce desligada) |
| 9 | Conferir as regras de despacho ao AutoJur | Este documento, seção 9 | Passar o despacho de `teste` para `real` |
| 10 | Retenção nas tabelas de `recepcao` | Rotina do dono do esquema | LGPD |
| 11 | Saber da migração `atom_rec` 0008 (cliente da pasta) | Banco, visão `recepcao.v_pasta` | — (aplicada com aval do Lucas) |
| 12 | ~~Trocar a chave do Datajud nos AJ · Baixas~~ **Feito pela ATOM em 15/12**, com aval do Lucas | `AJ · Baixas no Tribunal` e `AJ · Baixas · Repescagem do Datajud` (Cloud) | — |

---

## 1. Chaves do Supabase expostas (urgente)

As chaves de API do projeto (a "publishable" e a "secret") foram coladas numa conversa de trabalho. A ATOM **não usou nem guardou** nenhuma delas: todo acesso ao banco passa pelas credenciais do n8n.

- **Pedido:** gerar chaves novas no painel do Supabase (Project Settings → API Keys) e revogar as antigas.
- **Impacto esperado:** nenhum nos workflows, que usam as credenciais Postgres do n8n, e não as chaves da API do Supabase. Vale conferir se algum outro sistema do escritório usa essas chaves.

## 2. Migração `atom_rec` 0004 · data de nascimento complementar

A conferência de identidade (`recepcao.conferir_identidade`) lê `data_nascimento` de `recepcao.v_pessoa_interna`, que vem do espelho do AutoJur. Muitos clientes não têm a data no AutoJur.

A 0004 está pronta e ensaiada, mas não foi aplicada:
- cria `atom_rec.nascimento_complementar`, que só o dono do banco lê;
- recria `recepcao.v_pessoa_interna` **igual à da migração 0006 dele**, com uma única diferença: `data_nascimento` passa a ser `coalesce(espelho, atom_rec.nascimento_complementar)`, por um `left join`. O diff tem 2 linhas.

Garantias:
- se a migração 0006 dele rodar de novo, a visão volta ao original, sem erro;
- o desfazer (`hsadv/db/atom_rec/0004_desfazer.sql`) está pronto;
- arquivos: `hsadv/db/atom_rec/0004_nascimento.sql`, `0004_conferir.sql` e `0004_desfazer.sql`.

**Pedido:** aval para aplicar. A carga das datas vem depois, numa execução que não deixa os dados gravados no workflow, com relatório só de números.

**Situação em 17/12/2026:** o Lucas decidiu seguir com a planilha do escritório primeiro e, depois, o campo vindo do AutoJur.
- Conferido antes: a `recepcao.v_pessoa_interna` em produção é idêntica à da migração 0006 (mesma impressão digital `2e8e62c8…` em 14/12 e em 17/12), então a 0004 não sobrescreve nenhuma mudança sua.
- Ensaiado de novo no banco local: aplicar, repetir, desfazer e reaplicar.
- A carga está pronta: `hsadv/db/atom_rec/carga_nascimento.sql` (SQL fixo, dados só por parâmetro) e `hsadv/n8n/atom/carga_nascimento.py`. Casa pelo código da pessoa ou pelo CPF, confere o primeiro nome e devolve só contagens e números de linha.
- Para o teste da verificação de identidade, o cliente fictício recebe uma data inventada (`carga_nascimento_ficticio.sql`).
- **Aplicada em 17/12/2026**, com a liberação do Lucas. Conferência: tabela criada, a visão usa a complementar, nenhum papel do agente lê a tabela nem a `v_pessoa_interna`, 6.187 pessoas na visão. Impressão digital antes e depois: só `recepcao :: visao v_pessoa_interna` mudou (`db/atom_rec/evidencias/20261217_*`).
- O cliente fictício recebeu a data inventada 15/01/1990. Ele **não tem CPF** no AutoJur, e por isso a função ainda devolve `dados_insuficientes`: o teste da verificação precisa de um CPF no cadastro dele.
- Quando o AutoJur passar a enviar a data, a do espelho prevalece sozinha. Para voltar atrás: `0004_desfazer.sql`.

## 3. `midias_recebidas` no Núcleo

> **Feito pela ATOM em 14/12/2026** (caminho B, autorizado pelo Lucas). O script `hsadv/n8n/atom/nucleo_patch.py` aplica no Núcleo ao vivo só os trechos abaixo, cada um com a marca `ATOM 08c`, depois de guardar o JSON anterior em `hsadv/n8n/backup-nucleo/` (versão `31720539-…`, de 27/11/2026). No Núcleo há também a nota "Nota ATOM 08c" com a lista.
> 1. **Carregar sessão:** as mensagens não processadas trazem `midia_externa`. Na sessão nova (histórico vazio), vem também `conversas_anteriores`: o texto original das 3 últimas conversas do mesmo contato nos últimos 180 dias, até 60 mensagens, sem as de ensaio.
> 2. **Montar o turno:** `midias_recebidas` com os identificadores. Na primeira fala, o bloco `<conversas_anteriores>` entra na mesma mensagem de sistema do contexto do turno, até 20 mil caracteres, os mais recentes. Fica gravado no histórico, então o cache continua valendo.
> 3. **Preparar chamada:** um bloco `<complemento_atom>` no fim das instruções (como usar as conversas anteriores e o andamento) e a ferramenta `consultar_andamento` no fim das ferramentas.
> 4. **Preparar ferramentas:** `consultar_andamento` → `ATOM · REC · Ferramenta · consultar_andamento` (`g65asaL3lkOTm8D8`). Ela usa as mesmas travas do `consultar_minhas_pastas` e lê o Datajud do CNJ.
> 5. **Ferramentas simuladas, Interpretar e Verificações posteriores:** o nome novo entra como resposta simulada e como identificador interno.
>
> **Se o gerador do Dr. Fábio publicar o Núcleo de novo, essas mudanças somem.** O `ATOM · REC · Registro · Coletor` confere as marcas de hora em hora. Se elas sumirem, o resumo diário avisa, e a ATOM roda o script outra vez. O ideal é o Dr. Fábio levar estes trechos para o gerador e para o prompt; aí o script deixa de ser preciso.
>
> O texto abaixo é o pedido original, de 11/12.


O contexto do turno já tem o campo `midias_recebidas`, mas o nó **Montar o turno** passa sempre `[]`. A ferramenta `registrar_documento` exige que o identificador da mídia seja desta conversa, e ela já lê isso de `recepcao.mensagem.midia_externa`.

**Contorno tentado pela ATOM:** a Entrada grava `midia_externa = 'wa:<id da mensagem na Evolution>'` e acrescenta ao texto da mensagem `[arquivo recebido: <tipo>; identificador wa:<id>]`.

**Não basta.** No teste T14 (11/12, ferramentas reais), o modelo leu o texto mas respondeu que "o arquivo não chegou de um jeito que eu consiga registrar" e não chamou `registrar_documento`, porque o prompt manda confiar só em `midias_recebidas`. Hoje o canal WhatsApp **não registra documentos**: o arquivo fica guardado na mensagem (`midia_externa`), mas não vira protocolo nem tarefa com GED.

**Mudança proposta, em 2 nós:**

Em **Carregar sessão**, acrescentar a coluna:
```sql
       (select coalesce(jsonb_agg(m.midia_externa order by m.id), '[]'::jsonb)
          from recepcao.mensagem m
         where m.sessao_id = s.id and m.direcao = 'recebida' and m.processada_em is null
           and m.midia_externa is not null) as midias_nao_processadas,
```

Em **Montar o turno**, trocar:
```js
  midias_recebidas: [],
```
por:
```js
  midias_recebidas: Array.isArray(s.midias_nao_processadas) ? s.midias_nao_processadas : [],
```

Depois disso, a ATOM tira o identificador do texto. A mudança fica na Entrada, sem impacto no Núcleo.

## 4. Memória do contato no contexto do turno (item 55)

A memória **não pode entrar como mensagem**: o Núcleo junta o `conteudo` de todas as mensagens no texto da pessoa, e o modelo leria a memória como fala do cliente. Ela precisa de um bloco próprio no contexto do turno, que já é mensagem de sistema.

O que já existe, do lado da ATOM:
- `atom_rec.memoria_sessao`: um resumo de 2 a 4 frases por conversa encerrada, sem CPF, datas, valores ou saúde. É gerado pelo `ATOM · REC · Memória · Resumo`.
- `atom_rec.ficha_contato(contato_externo)`: devolve um jsonb só com dados já protocolados:
  - primeiro nome e perfil;
  - número de conversas;
  - última triagem;
  - últimos 5 pedidos;
  - agendamentos futuros;
  - documentos recebidos;
  - última transferência;
  - os 3 últimos resumos.
- O `recepcao_agente` já tem `execute` nessa função.

**Mudança proposta:**

Em **Carregar sessão**, acrescentar a coluna (só na primeira resposta da conversa, para não pesar os turnos seguintes):
```sql
       case when not s.primeira_resposta_enviada then atom_rec.ficha_contato(s.contato_externo) end as ficha,
```

Em **Montar o turno**, depois de `const contexto = montarContextoDoTurno({...});`:
```js
// Memória entre conversas (plano 08 da ATOM, item 25): só na primeira resposta e só se houver o que lembrar.
const f = s.ficha || null;
const temMemoria = f && (Number(f.conversas) > 1 || (f.resumos || []).length || f.ultima_triagem || (f.pedidos || []).length);
const memoria = temMemoria ? '\n<memoria_do_contato>\n' + JSON.stringify({
  conversas_anteriores: Math.max(0, Number(f.conversas) - 1),
  ultima_conversa_em: f.ultima_conversa_em,
  resumos: (f.resumos || []).map((r) => r.resumo),
  ultima_triagem: f.ultima_triagem,
  pedidos: f.pedidos,
  agendamentos: f.agendamentos,
}) + '\n</memoria_do_contato>' : '';
```
Em seguida, usar `contexto + memoria` onde hoje entra `contexto`.

No **prompt**, uma linha no item que descreve o contexto do turno:
> `memoria_do_contato`, quando aparece, resume o que a pessoa já tratou com o escritório em conversas anteriores. Use para dar continuidade (por exemplo, retomar o protocolo ou o horário combinado), sem repetir o resumo para a pessoa e sem tratá-lo como confirmação de identidade.

Até essa mudança, a ficha só é usada pela ATOM nas tarefas do AutoJur.

## 5. Vigia e tempo máximo no gerador dos `REC ·` (itens 44 e 45)

- Todos os `ATOM · REC ·` têm `errorWorkflow = ATOM · REC · Vigia` (id `Foh4eRfzdH8HRBqK`). O Vigia registra o erro em `atom_rec.evento` e alerta o número interno, no máximo 5 vezes em 10 minutos.
- Os `REC ·` gerados (Núcleo, Ferramentas, Especificação) não têm `errorWorkflow`.
- A Entrada da ATOM já trata a falha do Núcleo: passa a conversa à equipe, manda a mensagem padrão e alerta. Erro dentro de uma ferramenta, porém, só aparece como falha da ferramenta.

**Pedido:** no gerador, pôr em `settings`:
- `errorWorkflow: 'Foh4eRfzdH8HRBqK'`;
- `executionTimeout`: 600 s no Núcleo (já está) e 120 s nas Ferramentas.

## 6. Registro das mudanças (item 57)

- **Canal:** a Evolution API 2.3.7 substitui o Chatwoot. Os 6 workflows ligados ao Chatwoot foram desativados e arquivados, com backup em `hsadv/n8n/backup-chatwoot/`. O bloco `caixa` da especificação fica sem uso e pode sair na próxima publicação.
- **Ficha da transferência:** o `REC · Ficha · Caixa` (arquivado) foi substituído pela tarefa "Conversa passada para a equipe pelo agente" no AutoJur, criada pelo `ATOM · REC · Despacho`.
- **Criação no AutoJur:** o despacho cria pessoa (categoria Cliente, papel CLIENTE), pasta do tipo "Prospecção" e tarefas, todos com TAG "Recepção Virtual" e `migracao_id` (o AutoJur recusa repetição).
- **Conversas de teste:** as do canal WhatsApp em ensaio usam o prefixo `teste-wa-`, coberto pelo `REC · Teste · Limpeza` dele (`teste-%`).

## 7. Textos e regras (itens 51 a 54)

| Item | Pedido |
|---|---|
| 51 | Pergunta "é uma dúvida ou uma necessidade?" e aviso de que a consulta é cobrada, no prompt da triagem de novo contato |
| 52 | Fala do pré-agendamento: deixar claro que o horário é um pré-agendamento, que o escritório confirma, e que o presencial é na sala de reuniões da sede |
| 53 | Agendamento para cliente existente: hoje o pré-agendamento nasce da triagem (novo contato). Definir se cliente com pasta pode pré-agendar e com quem (responsável da pasta) |
| 54 | Arquivo e áudio: conferir as frases fixas da Entrada, abaixo |

Frases fixas que a Entrada da ATOM manda sem passar pelo modelo:

| Situação | Texto |
|---|---|
| Áudio | Não consigo ouvir áudios por aqui. Pode me escrever, por favor? |
| Arquivo recusado (tipo ou tamanho) | Esse tipo de arquivo eu não consigo receber por aqui. Se puder, envie em PDF, imagem, Word ou Excel, com até 16 MB. |
| Teto de custo do mês atingido | Recebemos a sua mensagem. Um atendente da nossa equipe vai continuar o seu atendimento por aqui. Permanecemos à disposição. |
| Falha do agente | Recebemos a sua mensagem. Ela foi encaminhada para a nossa equipe, que dará continuidade ao seu atendimento. Permanecemos à disposição. |
| Pré-agendamento confirmado | Olá! Seu atendimento está confirmado para \<dia>, às \<hora>, \<na sede do escritório Hostins Schramm \| por videoconferência; o link chega por aqui antes do horário>. Se precisar remarcar, é só avisar por aqui. |
| Pré-agendamento recusado | Olá! Não conseguimos manter o horário pré-agendado. Nossa equipe vai falar com você por aqui para combinar um novo horário. |

## 8. Retomada e lembrete (item 56)

Os dois ficam em `atom_rec.config` e **nascem desligados**:
- **Retomada:** uma única mensagem quando a triagem para há 4 h, e só em conversa que o cliente começou.
- **Lembrete:** às 18 h da véspera de atendimento confirmado.

**Pedido:** aval para ligar, e o texto de cada um.

**Situação em 17/12/2026:** ligados pelo Lucas, para os testes (`acao=cadencia` na Operação; a mudança fica no registro). Enquanto `somente_liberados` estiver ligado, só o número de teste da ATOM recebe. Os textos continuam provisórios, à espera dos seus.

## 9. Regras do despacho ao AutoJur (para conferir antes do modo `real`)

Hoje o despacho roda em **modo teste**: tudo vai para a pasta do cliente fictício TESTE ASSISTENTE VIRTUAL (pasta 9068), com o prefixo `[TESTE …]` no conteúdo, e nada de pessoa ou pasta é criado.

No modo `real`:

| Origem | Evento da tarefa | Para quem | Vínculo |
|---|---|---|---|
| Pedido de cliente (`registrar_solicitacao`) | Enviar/Responder Mensagem | Responsável da pasta (ou Cristiane Schramm) | Pasta do pedido; sem pasta, a pessoa |
| Documento (`registrar_documento`) | Análise de Documentos, com o arquivo no GED da tarefa | Responsável da pasta (ou Cristiane Schramm) | Pasta; sem pasta, a pessoa |
| Triagem de novo contato | ATIVIDADE INTERNA | Cristiane Schramm | Cria a pessoa (se o telefone não for de cliente) e a pasta "Prospecção" |
| Pré-agendamento | ATIVIDADE INTERNA "Confirmar pré-agendamento", com o link Confirmar/Recusar | Advogado do horário | Pessoa do contato (criada se preciso) |
| Pré-agendamento confirmado | Reunião Interna - primeiro atendimento, no horário, com o local | Advogado do horário | Idem |
| Transferência | ATIVIDADE INTERNA (URGENTE quando a prioridade é urgente) | Cristiane Schramm | Pessoa, se cliente |

Regras comuns a todas as tarefas:
- tipo de evento "Providência Interna";
- situação NOVA;
- TAG "Recepção Virtual";
- prazo no próximo dia útil (no mesmo dia se urgente);
- `migracao_id = rec-<origem>-<id>`, sem duplicar.

**Pedido:** conferir os nomes de evento e os responsáveis. A troca para `real` é um único valor em `atom_rec.config`.

**Pastas de teste por advogado (17/12/2026, pedido do Lucas).** Antes do modo `real`, o teste passa pelas pessoas de verdade:
- o escritório abre, no cliente fictício TESTE ASSISTENTE VIRTUAL, uma pasta ativa para cada advogado, com ele como responsável;
- no modo teste, a tarefa vai para a pasta de teste do advogado que a receberia de verdade, **em nome dele**, com o prefixo `[TESTE … pasta de teste de <nome>]`;
- quem não tiver pasta de teste continua como hoje: pasta 9068, com a Cristiane Schramm;
- o despacho acha as pastas sozinho, pelo espelho (pastas ativas do mesmo cliente da pasta 9068); não há lista a manter.

Correção feita junto: o pré-agendamento guarda o advogado com o tratamento ("Dr. Fábio Schramm") e o AutoJur usa o nome sem ele. O despacho agora tira o "Dr."/"Dra." antes de criar a tarefa; sem isso, o modo `real` teria a tarefa recusada.

## 10. Retenção nas tabelas de `recepcao` (LGPD)

O `ATOM · REC · Guarda` anonimiza só o que é da ATOM em `atom_rec`, depois de 180 dias por padrão (chave `guarda_dias`):
- texto dos envios;
- resumos;
- detalhe dos eventos;
- nome e ids do contato.

A anonimização das mensagens, sessões e históricos em `recepcao` continua com a rotina do dono do esquema, como previsto no desenho dele.

## 11. Migração `atom_rec` 0008 · cliente da pasta (aplicada em 14/12/2026)

- **Problema:** a coluna `recepcao.v_pasta.cliente_pessoa_id` lia `cliente_principal_pessoa_id`, que a consulta de pastas do AutoJur não envia. Ficava sempre nula, e o `consultar_minhas_pastas` respondia "indisponível" a todos.
- **Conferência** (só contagens, `evidencias/20261214_leitura_pasta_cliente.json`):
  - de 1.752 pastas ativas com `cliente_principal_id`, 1.751 têm esse código no cadastro de pessoas;
  - em 1.748 (99,8%), o nome também é igual;
  - a nota Q-36 da 0006 ("não é o código de pessoa") não se confirmou nos dados de hoje.
- **Mudança:** só a expressão dessa coluna. Ela vira `coalesce(original, pessoa com id = cliente_principal_id e o mesmo nome)`, pelo índice único `(consulta_id, chave_natural)` de `raw.registro`.
  - A definição anterior foi lida do banco e guardada em `atom_rec.visao_original`. O desfazer (`0008_desfazer.sql`) a recria igual.
  - Dono, privilégios e colunas não mudam. A visão não passa a depender de `atom_rec`.
- **Conferência depois:**
  - 4.383 pastas ligadas a 1.986 clientes, 1.748 delas ativas;
  - a pasta de teste 9068 ficou ligada;
  - a impressão digital dos esquemas mudou só no item `recepcao :: visao v_pasta` (`evidencias/20261214_impressao_*_0008.json`).
- **Se o Dr. Fábio rodar a 0006 dele de novo,** a visão volta ao original sem erro, e o `consultar_minhas_pastas` volta a responder "indisponível".

## 12. Chave do Datajud invalidada pelo CNJ (urgente para a apuração de 31/12)

Em 14/12/2026 o Datajud passou a recusar a chave pública gravada nos nós `Consultar Datajud` e `Repetir Recusadas` do `AJ · Baixas no Tribunal`, e na repescagem. A resposta foi `401` com "api key … has been invalidated".

- **Chave atual:** está publicada pelo CNJ em `datajud-wiki.cnj.jus.br/api-publica/acesso`, e a ATOM testou que funciona.
- **Pedido:** trocar o cabeçalho `Authorization` nesses nós antes do último dia do mês.
  - A ATOM **não alterou** os workflows `AJ ·`.
  - A ferramenta `consultar_andamento` da ATOM usa uma credencial própria do n8n da VPS, já com a chave nova.
- **Sugestão:** passar os nós para uma credencial `httpHeaderAuth`, para a próxima troca ser num lugar só.

> **Feito pela ATOM em 15/12/2026, a pedido do Lucas** ("muda isso já, deixa pronto"), com `hsadv/n8n/atom/datajud_chave.py`:
> - Trocado **só o valor da chave**, nos nós `Consultar Datajud` e `Repetir Recusadas` de:
>   - `AJ · Baixas no Tribunal` (`vJjCLdjh4A0srmoL`);
>   - `AJ · Baixas · Repescagem do Datajud` (`BypitXl0tl1filbz`).
>
>   Os dois continuam ativos, e o script conferiu que os nós diferem só na chave.
> - Nenhuma execução foi feita: sem e-mail, sem gasto da cota do Cloud, sem AutoJur.
> - Backup antes da troca em `hsadv/n8n/backup-datajud/`. No repositório, a chave aparece como `<chave_antiga>`.
> - Três workflows de teste arquivados pelo Dr. Fábio ainda têm a chave antiga. O n8n não deixa alterar arquivado, e eles não rodam:
>   - `3LeXAN9P8pWVKgu5`;
>   - `6bNTUQHvcgK5UCS2`;
>   - `InEtnFJ50n2IANta`.
> - A chave nova foi testada no Datajud em 15/12 e voltou HTTP 200.
