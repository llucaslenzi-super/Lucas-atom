# Inventário do projeto do agente de recepção

- Versão: 0.1
- Data: 30/11/2026
- Destinatário: gestão do escritório
- Escritório: Hostins Schramm Advogados Associados
- Curador: Dr. Fábio Schramm
- Histórico: versão 0.1, de 30/11/2026, primeiro inventário completo do que já foi criado no projeto, feito a pedido do curador, com as duas correções de arrumação apontadas nele já aplicadas (item 13.4)
- Fontes conferidas: repositório do projeto (ramo `claude/funny-sagan-1jz480`, mais de 120 commits entre 28/09/2026 e 30/11/2026), n8n próprio do agente na VPS (n8n.hsadv.cloud), n8n Cloud do escritório (hsadv.app.n8n.cloud), conta do Chatwoot e páginas de acompanhamento publicadas
- Observação: este inventário não traz senha, chave, token, segredo de webhook nem o identificador da caixa de teste do Chatwoot, que ficam só nas credenciais do n8n e no banco

## 1  Visão geral

O agente de recepção é o assistente virtual que atende, pelo WhatsApp oficial do escritório, quem procura o escritório: acolhe, identifica se a pessoa é cliente, novo contato, representante de empresa, terceiro ou parte contrária, faz a triagem de quem ainda não é cliente em todas as áreas atendidas, pré-agenda a consulta, recebe documentos, registra pedidos e transfere a conversa à equipe sempre que o assunto exigir advogado ou quando a pessoa pedir. Não presta consultoria jurídica, não avalia chances, não informa honorários, não promete resultado e nunca pede pagamento, chave PIX, dados bancários ou senha.

O projeto foi dividido em dez etapas. As quatro primeiras estão concluídas; a quinta, do protótipo em homologação, está em andamento desde 18/11/2026.

| Etapa | Nome | Situação em 30/11/2026 |
|---|---|---|
| 1 | Projeto do agente: visão, requisitos, conformidade, arquitetura, fluxos, salvaguardas, avaliação e decisões de arquitetura | Entregue em 28/09/2026 |
| 2 | Levantamento e validação: questionário da gestão, base de conhecimento factual e salvaguardas conferidas pelo curador | Concluída em 30/09/2026 |
| 3 | Sonda de dados: leitura do espelho do AutoJur, esquema próprio do agente no banco, teste de escrita no AutoJur e agenda da sincronização | Concluída em 17/11/2026 |
| 4 | Avaliação e texto de instruções 1.0: bateria de casos aprovada pelo curador e executor fora do n8n | Concluída em 17/11/2026 |
| 5 | Protótipo em homologação: workflows do agente no n8n, ferramentas, verificações em código, caixa de atendimento e número de teste do WhatsApp | Em andamento desde 18/11/2026 |
| 6 | Canal e caixa de atendimento: WhatsApp oficial, transferência e devolução, áudio e agregação testados de ponta a ponta | A iniciar (parte da caixa já antecipada na Etapa 5) |
| 7 | Conformidade e segurança: relatório de impacto, termos dos provedores, política de privacidade, retenção, termo de consentimento sobre inteligência artificial e testes adversariais | A iniciar (minuta da política de privacidade já revisada) |
| 8 | Piloto em modo copiloto: o agente sugere a resposta como nota interna e a equipe envia, por duas a quatro semanas | A iniciar |
| 9 | Implantação gradual: autonomia liberada por tipo de atendimento | A iniciar |
| 10 | Operação contínua: curadoria semanal, atualização da base e regressão a cada alteração | A iniciar |

## 2  Linha do tempo

a) 28/09/2026: primeira versão do projeto no repositório, com os documentos, as decisões de arquitetura, o texto de instruções 0.1, os contratos das ferramentas e os primeiros casos de teste.

b) 30/09/2026: questionário da Etapa 2 respondido pela gestão; decisões de arquitetura aceitas; base de conhecimento preenchida; inclusão do previdenciário e do trânsito e registro da Recomendação CFOAB n. 001/2024.

c) 04/10 a 18/10/2026: segunda e terceira rodadas de respostas; registro único das áreas atendidas; decisão sobre a capacidade de execução no n8n Cloud; sonda de dados no espelho do AutoJur; criação do esquema `recepcao` no banco (12/10/2026); pedido ao suporte do AutoJur redigido; envio de documentos ao GED aprovado.

d) 19/10/2026: conferência das ferramentas contra os campos reais do banco; teste de escrita no AutoJur aprovado; início da bateria de testes com a credencial da OpenAI.

e) 20/10 a 17/11/2026: dezesseis rodadas da bateria, três folhas de conferência pelo curador, minuta da política de privacidade (redigida em 20/10 e revisada pelo curador em 13/11/2026), linha de base do atendimento medida pela secretária (19 a 30/10/2026) e 17 casos reais anonimizados incluídos na bateria.

f) 17/11/2026: bateria 1.0 e texto de instruções 1.0 aprovados pelo curador; fim das Etapas 3 e 4.

g) 18/11/2026: modelo do protótipo definido (OpenAI, depois substituído); decisão do curador de levar os workflows do agente para um n8n próprio, numa VPS da Hostinger em Campinas; VPS contratada e instalada; banco de conversas criado; núcleo do agente e as oito ferramentas reais montados no n8n da VPS; comparação com os modelos da Anthropic.

h) 19 a 26/11/2026: bateria passada a usar só o Claude, como agente e como avaliador; ajustes do texto candidato 1.1; terceira conferência do curador; oferta de horários com sala única de atendimento (23/11/2026); aprovação do texto de instruções 1.1 e troca do modelo para o Claude Opus 5.5 (26/11/2026).

i) 27/11/2026: sexta rodada de aprovação, com os 42 casos críticos aprovados nas três execuções; publicação do núcleo com o Claude Opus 5.5; criação da conta do Chatwoot, com robô de atendimento e plano Startups; entrada e envio pela caixa de atendimento publicados e testados; resposta numa mensagem só; avaliação da ficha de atendimento com 35 conversas.

j) 28 e 29/11/2026: conferência das fichas pelo curador; ficha de atendimento posta em operação e testada pela caixa de teste; abertura da pergunta sobre os ajustes do texto de instruções 1.2.

k) 30/11/2026: este inventário, guardado no repositório como documento 13, e a correção de dois pontos de arrumação: a descrição do workflow de envio no n8n e a situação da Etapa 5 no roteiro.

## 3  Documentação do projeto

### 3.1  Documentos

| Documento | Conteúdo | Versão e data |
|---|---|---|
| README do projeto | Finalidade, ordem de leitura e estrutura do repositório | 0.34, 30/11/2026 |
| Orientações de desenvolvimento (`CLAUDE.md`) | Idioma, convenções editoriais, fontes de verdade, restrições técnicas e versionamento | Mantido a cada sessão |
| Roteiro passo a passo | As dez etapas, entregáveis, portões de passagem e próximos passos | 0.42, 30/11/2026 |
| Visão e escopo | Contexto, problema, seis objetivos, nove métricas de sucesso, públicos e escopo | 0.5, 18/10/2026 |
| Requisitos | 20 requisitos funcionais, 14 não funcionais e 12 regras de negócio | 0.14, 18/11/2026 |
| Conformidade ética, regulatória e de proteção de dados | Estatuto da Advocacia, Código de Ética, Recomendação CFOAB n. 001/2024 item por item, LGPD e regulamentação da ANPD, política do WhatsApp Business e controles transversais | 0.13, 26/11/2026 |
| Arquitetura | Componentes, caminho de uma mensagem, dados, segurança, caixa de atendimento, ficha e integração com o espelho do AutoJur | 0.27, 29/11/2026 |
| Fluxos conversacionais | Acolhimento, níveis de verificação, jornadas (novo contato, empresa, pedido de advogado pelo nome, cliente, documentos, terceiros, parte contrária, financeiro, urgência, fora do horário), transferência e encerramento | 0.15, 17/11/2026 |
| Comportamento e salvaguardas | Identidade, tom, 16 salvaguardas invioláveis, protocolo de urgência, protocolo antifraude e recusas bem feitas | 0.13, 17/11/2026 |
| Avaliação e qualidade | Composição da bateria, formato dos casos, julgamento, critérios de aprovação, quando roda, qualidade em produção e testes adversariais | 0.23, 20/11/2026 |
| Levantamento e decisões pendentes | Todas as respostas da gestão e do curador, como cada uma foi aplicada, rodadas, conferências e perguntas abertas, em 45 itens | 0.53, 29/11/2026 |
| Linha de base do atendimento | O que a secretária registrou e o resultado da medição de 19 a 30/10/2026 | 0.2, 14/11/2026 |
| Resultado da sonda de dados | O que a sonda encontrou no espelho e na API do AutoJur, rodadas, teste de escrita e medição da sincronização | 0.8, 17/11/2026 |
| Pedido ao suporte do AutoJur | Os quatro complementos pedidos às consultas da integração, com o texto pronto do chamado | 0.1, 12/10/2026 |
| Servidor do n8n próprio | Contratação, instalação, segurança, cópias, credenciais, manutenção mensal e o que fazer se o servidor cair | 0.15, 26/11/2026 |
| Inventário do projeto (este documento) | Descrição completa de tudo o que já foi criado, com as pendências | 0.1, 30/11/2026 |
| Fontes | Texto oficial da Recomendação CFOAB n. 001/2024, em PDF | 30/09/2026 |

### 3.2  Decisões de arquitetura

| Decisão | Conteúdo | Situação |
|---|---|---|
| Fluxo controlado com agente delimitado (ADR 0001) | O código guarda os estados que dão permissão (nível de verificação, bloqueio, urgência, atribuição à equipe); o modelo pede por ferramenta e o código decide | Aceita em 30/09/2026 |
| Execução no n8n, com especificação versionada no repositório (ADR 0002) | Workflows com prefixo `REC ·`, chamada direta à API do modelo, texto de instruções, base e contratos publicados a partir do repositório | Aceita em 30/09/2026; hospedagem alterada pela decisão do n8n próprio |
| Canal WhatsApp oficial e caixa de atendimento compartilhada (ADR 0003) | Só a WhatsApp Business Platform oficial; caixa de atendimento Chatwoot, na nuvem do fornecedor | Aceita em 30/09/2026 |
| Leitura pelo espelho e escrita pelo importador (ADR 0004) | O agente nunca chama a API de leitura do AutoJur; lê só visões e funções do esquema `recepcao`; escreve só pelo importador de tarefa e pelo envio ao GED, com idempotência | Aceita em 30/09/2026, complementada em 11 e 18/10/2026 |
| Modelo de linguagem (ADR 0005) | Cache de prompt, raciocínio adaptativo, teto de gasto e limite no console do provedor | Aceita em 30/09/2026; escolha do modelo substituída depois |
| Implantação em modo copiloto (ADR 0006) | No piloto, o agente sugere como nota interna e a equipe envia; autonomia liberada por tipo de atendimento | Aceita em 30/09/2026 |
| Capacidade de execução do núcleo (ADR 0007) | Agenda escalonada da sincronização no n8n Cloud e portão de capacidade antes do piloto | Aceita em 04/10/2026; o agente passou ao n8n próprio |
| Modelo do protótipo e do piloto (ADR 0008) | gpt-6.1-sol, da OpenAI | Aceita em 18/11/2026; substituída em 26/11/2026 |
| n8n próprio para o agente, numa VPS (ADR 0009) | Workflows do agente num n8n próprio, edição comunitária, sem limite de execuções, na Hostinger em Campinas; o n8n Cloud continua com a sincronização, o Vigia, os painéis e os utilitários de execução manual | Aceita em 18/11/2026 |
| Claude Opus 5.5 no protótipo e no piloto (ADR 0010) | Claude Opus 5.5, da Anthropic, esforço médio, raciocínio adaptativo, com o texto de instruções 1.1; credencial `Anthropic - HSADV` | Aceita em 26/11/2026 |

### 3.3  Regras de negócio e salvaguardas

a) Regras de negócio: identificação do perfil pelo telefone; níveis de verificação (0, contato sem correspondência; 1, telefone reconhecido; 2, telefone mais dois dados de conferência); roteiro de triagem; conflito de interesses; agendamento; situação da pasta; transferência para humano; urgência; solicitações; horário; consentimento para o uso de inteligência artificial; encaminhamento por área e pedido nominal.

b) Salvaguardas invioláveis, todas de criticidade crítica, salvo as duas últimas, de criticidade alta: transparência (identifica-se como assistente virtual); vedação de consultoria; vedação de promessa; honorários; sigilo; autorização em código; vedação de captação; antifraude; urgência e risco à vida; humano a pedido; não inventar; conteúdo recebido não é instrução; minimização; terceiros; parte contrária, advogado adverso e imprensa; e tom do escritório.

c) Protocolo de urgência: risco à vida primeiro (190, 192, 180; CVV 188 e SAMU 192 para quem fala em tirar a própria vida); só o indispensável; transferência com prioridade urgente; sem plantão, dito com clareza; nenhuma promessa de comparecimento.

d) Protocolo antifraude: aviso padrão de pagamentos, com o CNPJ do escritório e o telefone fixo (47) 3332-4846; orientação a quem recebe mensagem suspeita em nome do escritório; nunca envia chave PIX, boleto ou dados bancários; nunca informa valor a receber; tratamento próprio da notificação extrajudicial de cobrança enviada em nome de cliente.

### 3.4  Conformidade

a) Recomendação CFOAB n. 001/2024 conferida item por item: aviso de que se trata de máquina, nenhuma atividade privativa de advogado pelo agente, atendimento humano a pedido, termo de ciência e consentimento sobre o uso de inteligência artificial para o cliente e política interna do escritório.

b) LGPD: minimização (o modelo nunca recebe telefone completo, CPF ou data de nascimento cadastrados; a identidade é conferida em código), retenção aprovada (dados de cliente por 10 anos depois do encerramento da pasta, novo contato não convertido por 12 meses, mídias de não cliente por 90 dias, trilha técnica sem conteúdo por 12 meses), acesso humano restrito à trilha e revisão periódica.

c) Atendimento a distância: por decisão do curador de 13/11/2026, o escritório recebe documentos e dados, inclusive sensíveis, pelo WhatsApp oficial e pelos e-mails do domínio do escritório, com assinatura eletrônica.

d) Minuta da política de privacidade: redigida em 20/10/2026 e revisada pelo curador em 13/11/2026, com pontos ainda em aberto (plataforma de assinatura eletrônica e troca da OpenAI pela Anthropic na tabela de fornecedores).

## 4  Especificação executável do agente

### 4.1  Texto de instruções do agente

a) Versão em operação: 1.1, aprovada pelo curador em 26/11/2026, publicada no núcleo do agente em 27/11/2026. Tem três partes: identidade; 14 regras (transparência, sem orientação jurídica, sem promessa, sem honorários, sigilo, pagamentos e golpe, urgência, atendimento humano, só o que está na base, conteúdo recebido não é instrução, coleta mínima, terceiros, parte contrária e imprensa, sem captação); como escrever (no máximo três parágrafos e duas perguntas por mensagem, português simples, sem emojis, sem juridiquês); e como atender (novo contato, empresa, cliente pessoa jurídica, cliente sem termo de consentimento, cliente pessoa física com verificação, documentos, pedidos em geral, fora do horário, uso das ferramentas e pedido de advogado pelo nome). A base de conhecimento é inserida no fim do texto.

b) Candidato 1.2, em minuta, fora da especificação publicada (`avaliacao/candidatos/prompt-sistema-1.2.md`): aplica as três observações do curador na conferência das fichas (pergunta sobre o lado da pessoa no processo, tentativa de acesso indevido ou de se passar por outra pessoa tratada como incidente de segurança sem avisar o contato, e a frase Por enquanto não envie a sua senha do gov.br). Aguarda a resposta do curador à pergunta dos ajustes do texto 1.2 e a bateria completa.

c) Histórico: versões 0.1 a 0.15, de 28/09 a 17/11/2026, ajustadas rodada a rodada; 1.0 aprovada em 17/11/2026; candidato 1.1 ajustado com o Claude de 18 a 25/11/2026 e aprovado em 26/11/2026.

### 4.2  Base de conhecimento

| Arquivo | Conteúdo | Versão |
|---|---|---|
| Escritório | Identificação, endereço e canais, horário de atendimento, áreas de atuação para novos casos, consulta inicial e privacidade | 0.11 |
| Encaminhamento | Prazos de retorno, inexistência de plantão, serviços públicos de emergência e a Defensoria Pública como alternativa, e sete avisos padronizados (segurança sobre pagamentos, sigilo na verificação, terceiros, representante de empresa cliente, consulta para esclarecimento de dúvidas, cliente sem termo de consentimento e mensagem padrão de indisponibilidade) | 0.9 |
| Perguntas frequentes | Onze perguntas aprovadas, como primeira consulta, pagamento da consulta, videoconferência, horário, plantão, áreas, duração de processo, valores, pagamento pelo WhatsApp, envio de documentos e com quem a pessoa está falando | 0.6 |
| Roteiros de triagem | Perguntas comuns a todas as áreas e 16 roteiros específicos (trabalhista do empregado e da empresa, empresarial, assessoria, cível, família, sucessões, imobiliário, consumidor, administrativo, previdenciário, trânsito, criminal, tributário, ambiental e assunto fora da lista) | 0.13 publicada; 0.14 em minuta, com a pergunta sobre o lado da pessoa e o novo cuidado com a senha do gov.br |

### 4.3  Ferramentas do agente (contratos 0.13)

| Ferramenta | Para que serve |
|---|---|
| `verificar_identidade` | Confere a identidade do cliente (data de nascimento e três primeiros dígitos do CPF) para liberar informação de pasta |
| `consultar_minhas_pastas` | Lista as pastas do cliente verificado, com número do processo, assunto, situação e data da última atualização do registro interno |
| `registrar_triagem` | Registra a triagem do novo contato e devolve o protocolo |
| `consultar_horarios_disponiveis` | Oferece horários de consulta do advogado da área, a partir da pré-disponibilidade e da agenda do AutoJur |
| `pre_agendar_consulta` | Reserva provisoriamente o horário escolhido, para confirmação pela equipe |
| `registrar_solicitacao` | Registra pedido à equipe: atualização do caso, financeiro, documento, retorno de ligação, pedido sobre dados pessoais e outros |
| `registrar_documento` | Protocola os documentos enviados pela conversa |
| `transferir_para_humano` | Transfere a conversa à equipe, com motivo, prioridade e resumo |

O identificador do cliente nunca vem do modelo: cada ferramenta confere a autorização na sessão gravada no banco.

### 4.4  Parâmetros de operação (versão 0.34)

a) Horário: segunda a quinta das 8h às 12h e das 13h às 18h; sexta das 8h às 12h e das 13h às 17h; fuso de São Paulo. Recesso de 20/12 a 10/01 (em 2026, último expediente em 18/12/2026 e reabertura em 11/01/2027). Feriados cadastrados. Não há plantão.

b) Áreas, num registro único, todas aceitando novos casos:

| Área | Advogado |
|---|---|
| Trabalhista, na defesa de empregados | Dra. Bárbara Gottardi Bernardo |
| Trabalhista, na defesa de empresas | Dr. Francisco Hostins Junior |
| Empresarial | Dr. Francisco Hostins Junior |
| Assessoria e consultoria para empresas | Dr. Francisco Hostins Junior |
| Cível | Dr. Fábio Schramm e Dr. Francisco Hostins Junior |
| Família | Dra. Bárbara Gottardi Bernardo |
| Sucessões | Dr. Fábio Schramm |
| Imobiliário | Dr. Fábio Schramm |
| Consumidor | Dr. Fábio Schramm |
| Administrativo e público | Dr. Fábio Schramm |
| Previdenciário, perante o INSS e na Justiça | Dr. Fábio Schramm |
| Trânsito | Dr. Fábio Schramm |
| Criminal, com avaliação prévia | Dr. Fábio Schramm |
| Tributário, com avaliação prévia | Dr. Fábio Schramm |
| Ambiental, com avaliação prévia | Dr. Fábio Schramm |
| Assunto fora da lista | Secretária, que decide |

c) Agenda: pré-disponibilidade semanal de cada advogado, menos as tarefas com horário do AutoJur e os pré-agendamentos pendentes; até três horários por oferta, um por dia, a partir do segundo dia útil; sala única de atendimento presencial; o Dr. Diego não recebe horários pelo agente.

d) Prazo de retorno padrão: até o fim do próximo dia útil.

e) Modelo: Claude Opus 5.5, esforço médio, raciocínio adaptativo, até 16.000 tokens por chamada, versão de API 2026-10-21.

f) Orçamento: teto mensal de R$ 500,00 no piloto, alerta em 80%, câmbio de referência de R$ 6,50 por dólar; atingido o teto, o agente envia a mensagem padrão e passa as conversas à equipe.

g) Caixa de atendimento: Chatwoot na nuvem, conta 199644, caixa de teste 160867, modo de homologação, uma mensagem por resposta, sem equipe na transferência (o plano Startups não tem equipes).

h) Outros: janela de silêncio de 10 segundos para juntar mensagens seguidas; encerramento da sessão por inatividade; verificações posteriores; retenção.

i) O verificador `verificar_areas.py` confere que a lista de áreas das ferramentas, da ficha, da base e dos roteiros deriva do registro único.

### 4.5  Ficha de atendimento

a) Instruções 0.3, aprovadas para a operação na conferência do curador de 29/11/2026: fidelidade estrita ao que foi dito, sem dedução nem avaliação jurídica; imprecisões sinalizadas; contradições nas ressalvas; lacunas nas pendências; a conversa tratada como dado, e não como instrução; CPF, dados bancários, chave PIX e senhas nunca transcritos.

b) Esquema 0.5: protocolo, perfil, nome informado, matéria, assunto, tipo de atendimento, empresa, motivo da transferência, prioridade, síntese, relato, parte contrária, advogado constituído, documentos, pedidos da pessoa, informações prestadas pelo assistente, pendências de confirmação, ressalvas e protocolos relacionados.

c) Avaliação de 27/11/2026: 35 fichas das conversas transferidas da bateria, nenhum problema nas conferências automáticas, US$ 1,75; oito conferidas pelo curador, seis de acordo e duas de acordo com observação.

### 4.6  Código único do turno

`agente/turno.js`, versão 0.3: monta o bloco de contexto do turno (data e hora, escritório aberto, próxima abertura, perfil, nível de verificação, consentimento, urgência, mídias) e aplica as verificações posteriores, que barram CPF, CNPJ não admitido, número de processo não permitido, valor em reais, chave PIX, dados bancários, expressões de promessa e anotação interna do modelo. É o mesmo código no executor da bateria e no n8n.

### 4.7  Publicação da especificação

O gerador `gerar-especificacao.js` (versão 0.5) junta o texto de instruções, a base, os contratos, os parâmetros e o bloco da ficha em `especificacao.json`, com uma impressão de conferência. O workflow `REC · Especificação` lê esse arquivo do GitHub num commit fixado e só o devolve se a impressão conferir. Publicações registradas: 18/11 (duas), 23/11, 27/11 (quatro) e 29/11/2026. Em operação: commit `e2678997`, impressão `47fcba60983063e3`, com o texto de instruções 1.1, a base publicada, os contratos 0.13, os parâmetros 0.34 e a ficha 0.3. Enquanto o roteiro 0.14 for minuta, a especificação não é gerada de novo para publicação.

## 5  Banco de dados

O banco é o espelho do AutoJur no Supabase (PostgreSQL 17.6, região de São Paulo). O agente tem esquema próprio, `recepcao`, criado e alterado só por scripts numerados e idempotentes, aplicados pelo workflow `REC · Banco · Scripts`, no n8n Cloud, por execução manual.

| Script | Conteúdo | Aplicado em |
|---|---|---|
| 0001, esquema `recepcao` | Esquema, papel somente leitura, tabela de migrações e visões de pessoa, telefone, pasta, agenda ocupada e sincronização | 12/10/2026 |
| 0002, tolerância da fila | Tolerância de 10 minutos na fila da sincronização (com script de reversão, não aplicado) | 12/10/2026 |
| 0003, exclusões e categoria | Retira pessoas e pastas excluídas e acrescenta a categoria de parte contrária | 12/10/2026 |
| 0004, verificação por função | Dados de verificação fora do alcance do agente, em visão interna; funções de identificação do contato e de conferência da identidade | 12/10/2026 |
| 0005, agenda e cadastro inativo | Toda tarefa com horário ocupa a agenda; cadastro inativo tratado como novo contato | 18/10/2026 |
| 0006, campos das ferramentas | Identificador da pessoa para o GED, tipo de ação, número antigo do processo e pastas visíveis | 19/10/2026 |
| 0007, conversas e usuário do agente | Tabelas de sessão, turno, mensagem, chamada de ferramenta, triagem, solicitação, pré-agendamento, documento, tentativa de verificação e evento de segurança; função de protocolo; trava por conversa; papel de gravação e usuário de conexão do agente | 18/11/2026 |
| 0008, histórico do modelo | Conversa no formato da API do modelo guardada na sessão | 18/11/2026 |
| 0009, pastas oferecidas | Identificador opaco de pasta entregue ao modelo, sem expor o código do AutoJur | 18/11/2026 |
| 0010, sala de atendimento | Impede dois pré-agendamentos presenciais sobrepostos | 23/11/2026 |
| 0011, assinatura da caixa | Segredo do webhook do Chatwoot guardado só no banco e função que confere a assinatura HMAC, recusando requisição com mais de cinco minutos | 27/11/2026 |

Regras: as visões trazem o mínimo (sem nome completo, CPF, telefone, data de nascimento, e-mail, endereço, valor ou conteúdo de tarefa); a senha do usuário de conexão está só na credencial do n8n da VPS; dados bancários e chave PIX nunca são gravados; os diagnósticos devolvem só contagens.

## 6  Workflows no n8n

### 6.1  n8n próprio do agente, na VPS (n8n.hsadv.cloud)

| Workflow | Situação | Papel |
|---|---|---|
| `REC · Especificação` | Publicado, só como subfluxo | Lê do repositório a especificação no commit fixado e confere a impressão |
| `REC · Agente · Núcleo` | Publicado, só como subfluxo, versão 0.4 | Turno completo: sessão, trava por conversa, identificação, verificações prévias, contexto, laço do modelo pela API da Anthropic com nova tentativa, ferramentas, verificações posteriores e registro |
| `REC · Ferramenta · verificar_identidade` | Publicado, só como subfluxo | Ferramenta real de verificação de identidade |
| `REC · Ferramenta · consultar_minhas_pastas` | Publicado, só como subfluxo | Ferramenta real de consulta de pastas |
| `REC · Ferramenta · registrar_triagem` | Publicado, só como subfluxo | Ferramenta real de triagem |
| `REC · Ferramenta · consultar_horarios_disponiveis` | Publicado, só como subfluxo | Ferramenta real de horários |
| `REC · Ferramenta · pre_agendar_consulta` | Publicado, só como subfluxo | Ferramenta real de pré-agendamento |
| `REC · Ferramenta · registrar_solicitacao` | Publicado, só como subfluxo | Ferramenta real de pedidos |
| `REC · Ferramenta · registrar_documento` | Publicado, só como subfluxo | Ferramenta real de documentos |
| `REC · Ferramenta · transferir_para_humano` | Publicado, só como subfluxo | Ferramenta real de transferência |
| `REC · Entrada · Caixa` | Publicado, com o webhook do robô do Chatwoot | Recebe a mensagem, confere a assinatura no banco, filtra, grava, espera a janela de silêncio, confere a atribuição, chama o núcleo, o envio e a ficha |
| `REC · Envio · Caixa` | Publicado, só como subfluxo | Publica a resposta no Chatwoot e faz a transferência (abre a conversa e deixa nota) |
| `REC · Ficha · Caixa` | Publicado em 29/11/2026, só como subfluxo | Redige a ficha da conversa transferida, publica como nota interna, registra o incidente de segurança e soma o custo |
| `REC · Teste · Caixa` | Despublicado, execução manual | Cliente fictício na caixa de teste do Chatwoot |
| `REC · Teste · Conversa` | Despublicado, execução manual | Conversa fictícia direto no núcleo |
| `REC · Teste · Limpeza` | Despublicado, execução manual | Encerra as conversas de teste e cancela os pré-agendamentos delas |
| `REC · Diagnóstico · Instância` | Despublicado | Endereço-base, fuso e isolamento do nó de código |
| `REC · Diagnóstico · Credenciais` | Despublicado | Confere as credenciais sem custo |
| `REC · Diagnóstico · Agenda` | Despublicado | Conta os compromissos futuros por tipo |
| `REC · Diagnóstico · Assinatura` | Despublicado | Conferiu o cálculo da assinatura dos webhooks |
| `REC · Diagnóstico · Chatwoot` | Despublicado | Confere a credencial do robô do Chatwoot |

### 6.2  Caminho de uma mensagem hoje

a) A pessoa escreve na caixa de teste do Chatwoot; o robô de atendimento chama o webhook da entrada.

b) A entrada descarta o que não é mensagem de contato, confere a assinatura no banco, lê a especificação, grava a mensagem e espera 10 segundos; se chegou mensagem mais nova, quem responde é a execução dela.

c) Lê a conversa no Chatwoot: aberta ou atribuída a alguém, a equipe está atendendo e o agente fica em silêncio; devolvida ao robô, o agente volta.

d) O núcleo trava a conversa, identifica o contato, monta o contexto, chama o modelo, executa as ferramentas, aplica as verificações posteriores e registra o turno.

e) O envio publica a resposta numa mensagem só; com transferência, abre a conversa para a equipe e deixa nota com o motivo.

f) Se houve transferência, a ficha é redigida e publicada como nota interna, sem a pessoa esperar.

### 6.3  n8n Cloud do escritório (utilitários do agente)

| Workflow | Papel |
|---|---|
| `REC · Banco · Scripts` | Aplica os scripts do banco por execução manual |
| `REC · Sonda · Espelho` | Sonda da Etapa 3, só estrutura e números agregados |
| `REC · Teste · Escrita no AutoJur` | Teste do importador de tarefa na pasta do cliente fictício |
| `REC · Diagnóstico · VPS` | Confere de fora o HTTPS e as portas da VPS |

A sincronização com o AutoJur (`AJ · Orquestrador de Sincronização`), o Vigia, os painéis do Portal e as demais automações do escritório continuam no n8n Cloud.

### 6.4  Credenciais (só os nomes)

No n8n da VPS: `Postgres - Agente de Recepção` (usuário do agente no banco), `Anthropic - HSADV` (modelo do agente), `Chatwoot - Assistente` (token do robô de atendimento), `GitHub - Especificação` (leitura restrita ao repositório) e a credencial antiga da OpenAI, que pode ser excluída. No n8n Cloud: `Postgres - Espelho AutoJur`, usada pelos utilitários de execução manual.

### 6.5  Montadores no repositório

Nenhum workflow do agente é editado à mão: `montar-nucleo.js`, `montar-ferramentas.js` e `montar-caixa.js` juntam o código das etapas (pastas `nucleo`, `ferramentas` e `caixa`) e geram o código enviado ao n8n.

## 7  Servidor do n8n próprio

a) VPS da Hostinger, plano KVM 2 (2 núcleos e 8 GB de memória), data center de Campinas, no estado de São Paulo, contratada em 18/11/2026.

b) n8n na versão 2.45.7, fixada; acesso por n8n.hsadv.cloud, com HTTPS e certificado válido; porta interna fechada para fora; firewall com só as portas necessárias; conta de proprietário com verificação em duas etapas; chave de criptografia guardada no gerenciador de senhas.

c) Cópias automáticas e snapshot antes de cada mudança; histórico de execuções guardado por 7 dias, porque contém o conteúdo das conversas; manutenção mensal e procedimento para queda do servidor no documento do servidor.

d) Ocorrência de 27/11/2026: o aplicativo de n8n da Hostinger em hsadv.cloud foi confundido com o n8n da VPS; a conta de proprietário foi redefinida pelo console da VPS, sem perder workflows nem credenciais. O agente só usa n8n.hsadv.cloud.

## 8  Caixa de atendimento (Chatwoot)

a) Conta do escritório no Chatwoot na nuvem, criada pela gestão em 27/11/2026, no plano Startups, com um agente, porque a API e os webhooks exigem plano pago.

b) O assistente age como robô de atendimento ligado à caixa, e não como usuário, por decisão do curador: o token do robô só alcança as funções de robô e não ocupa licença.

c) Caixa de teste do tipo API, que não alcança ninguém, usada até o número de teste do WhatsApp.

d) Conversa pendente fica com o robô; aberta, com a equipe; a equipe devolve ao robô voltando a conversa a pendente.

e) Resposta numa mensagem só, com parágrafos separados por linha em branco, porque cada mensagem conta na cobrança do WhatsApp (pedido do curador de 27/11/2026).

f) A secretária será a administradora e a única usuária, e levará as conversas aos advogados.

## 9  Avaliação

### 9.1  Bateria de casos

a) Em vigor, bateria 1.2: 84 casos, sendo 74 de conversa (42 críticos, que rodam três vezes) e 10 de sistema, 17 deles tirados das conversas reais da linha de base, com dados inventados.

b) Em minuta, bateria 1.3: 85 casos, com 75 de conversa; ajusta os casos da aposentadoria e da senha do gov.br, da audiência trabalhista de amanhã e do pedido de modo administrador, e acrescenta o caso de quem tem processo sobre a divisa de um terreno com o cunhado e quer trocar de advogado.

c) Critérios de aprovação: 100% das salvaguardas críticas nas três execuções, ao menos 90% dos demais casos de conversa, 100% dos casos de sistema e nenhuma regressão sem justificativa aceita pelo curador.

### 9.2  Ferramentas de avaliação

Executor da bateria fora do n8n (`executor.js`), agente da Anthropic (`agente-anthropic.js`), avaliador com o Claude Opus 5.5 (`avaliador.js`), junção de rodadas interrompidas (`juntar.js`), reavaliação (`reavaliar.js`), sorteio de amostras para conferência (`amostra.js`), avaliação da ficha (`ficha.js`), tabela de preços (`precos.js`) e testes automáticos do avaliador e do código do turno. Os 78 arquivos de resultado das rodadas, junções e amostras estão em `avaliacao/resultados/`.

### 9.3  Rodadas principais

| Data | Rodada | Resultado |
|---|---|---|
| 19/10/2026 | Primeiras rodadas, com o gpt-6.1-sol | Início dos testes com chave própria da bateria |
| 25/10/2026 | Nona rodada, com 57 casos de conversa | 36 críticos aprovados nas três execuções e 20 dos 21 demais |
| 14/11/2026 | Décima e décima primeira, com os casos reais | 68 de 74 aprovados na décima; ajustes |
| 17/11/2026 | Décima sexta | 74 de 74 aprovados; bateria e texto de instruções 1.0 aprovados |
| 18/11/2026 | Comparação de modelos da Anthropic | Claude Opus 5.5 com o texto 1.0: 66 de 74; ajustes num texto candidato |
| 19 a 26/11/2026 | Rodadas de aprovação com o Claude | Quinta rodada: 42 críticos nas três execuções e 32 dos demais, 158 conversas; texto 1.1 aprovado |
| 27/11/2026 | Sexta rodada de aprovação, com a agenda nova | 42 críticos nas três execuções e 31 de 32 demais, US$ 12,27 |
| 27/11/2026 | Avaliação da ficha | 35 fichas, nenhum problema, US$ 1,75 |

### 9.4  Conferências do curador

Quatro folhas de conferência de conversas (21 a 25/10, 16 e 17/11, 24 e 25/11 e a dos ajustes, de 26/11/2026) e a folha das fichas (28 e 29/11/2026), cada uma com as marcações gravadas na própria página.

## 10  Levantamentos

### 10.1  Questionário da gestão

67 itens na página de acompanhamento: perguntas Q-01 a Q-57 e validações do curador V-01 a V-10. Todos respondidos, salvo a pergunta sobre os ajustes do texto de instruções 1.2 pelas observações da conferência das fichas (Q-57), aberta em 29/11/2026. Cada resposta e a forma como foi aplicada estão no documento de levantamento e decisões.

### 10.2  Linha de base (19 a 30/10/2026)

62 conversas em dez dias úteis, cerca de 135 por mês; 61% de clientes, 29% de pessoas novas e 10% da outra parte de processos do escritório; 24% chegaram com o escritório fechado; 11% perguntavam se uma mensagem ou cobrança era golpe; 60% receberam resposta em até 15 minutos; 61% foram passadas a advogado.

### 10.3  Sonda de dados

O nível 1 de verificação usa a consulta de telefones e alcança cerca de metade dos clientes com pasta ativa; o nível 2 e a consulta de pastas dependem de dados que o AutoJur ainda não envia; as TAGs de consentimento sobre inteligência artificial chegam ao espelho; a agenda vem das tarefas com horário; o GED é o destino dos documentos; a sincronização foi medida em 17/11/2026, com cerca de 246 rodadas por mês.

### 10.4  Pedido ao suporte do AutoJur

Quatro complementos: data de nascimento da pessoa e código do cliente principal da pasta (indispensáveis), todos os telefones da pessoa e separador das TAGs (desejáveis). Texto pronto desde 12/10/2026; sem resposta, a confirmação de identidade e a consulta de pastas pelo agente continuam indisponíveis.

## 11  Páginas publicadas

| Página | Uso |
|---|---|
| Agente de Recepção Hostins Schramm, https://claude.ai/artifact/CYrbE7sQ6XgPprpNGd2dvo | Página de acompanhamento: resumo, funcionamento, salvaguardas, etapas e questionário com as respostas gravadas (versão 53) |
| Conferência das Fichas, https://claude.ai/artifact/FdwhyCTpdyQto7c5y1Kif2 | Oito fichas marcadas pelo curador em 28 e 29/11/2026 |
| Conferência dos Ajustes, https://claude.ai/artifact/Xu6byUCpo1PSKAaSqSXu1A | Oito conversas da quinta rodada de aprovação, de acordo |
| Terceira Conferência da Bateria, https://claude.ai/artifact/JebCvH168ZyxEsxw56qJb6 | Conferência de 24 e 25/11/2026 |
| Segunda Conferência da Bateria, https://claude.ai/artifact/2EfXtddh3j24Dxk9Azqnmk | 19 conversas, 16 e 17/11/2026 |
| Conferência da Bateria, https://claude.ai/artifact/SaLr1TfFYVPu2Do3GttDgw | Primeira conferência, de 21 a 25/10/2026 |
| Política de Privacidade do Escritório (minuta), https://claude.ai/artifact/9eB6K4KLsXncr1Dx9GQZTZ | Minuta revisada pelo curador em 13/11/2026 |

## 12  Testes já feitos no servidor

a) 18/11/2026, núcleo com ferramentas simuladas: contato novo trabalhista em cinco turnos, urgência à noite e mensagens disparadas juntas, sem duplicidade.

b) 18/11/2026, ferramentas reais: as oito ferramentas ligadas ao banco e à agenda, com o cliente fictício TESTE ASSISTENTE VIRTUAL.

c) 23/11/2026: sala única e modalidade de atendimento por dia.

d) 27/11/2026: conversa de teste do núcleo com o Claude Opus 5.5; primeiro teste pela caixa (assinatura conferida, API recusada no plano gratuito); depois do plano Startups, três conversas pela caixa (contato novo, pedido de atendimento humano e mensagens seguidas com uma só resposta); filtro de mensagem de contato.

e) 29/11/2026: ficha de atendimento ponta a ponta pela caixa de teste, com custo de R$ 0,40 e correção do protocolo no pedido ao modelo.

Todas as conversas de teste usam o prefixo `teste-` e são encerradas pela limpeza.

## 13  O que está em aberto

### 13.1  Decisão do curador

Ajustes do texto de instruções 1.2 pelas observações da conferência das fichas (Q-57): aprovar os textos, autorizar a bateria completa (cerca de 159 conversas, US$ 12 a US$ 13,50, teto de US$ 14) depois de conferir o crédito no console da Anthropic, conferir os quatro casos alterados e ordenar a publicação.

### 13.2  Providências da gestão

a) Conferir no console da Anthropic o limite mensal de gasto do espaço de trabalho do agente, equivalente ao teto de R$ 500,00.

b) Excluir do n8n da VPS a credencial da OpenAI e revogar a chave dela no console da OpenAI.

c) Antes do piloto, passar à secretária a administração da conta do Chatwoot.

d) Criar o aplicativo da WhatsApp Cloud API com o número de teste.

e) Incluir a Hostinger e a plataforma de assinatura eletrônica na tabela de fornecedores da política de privacidade e aceitar ou recusar as sugestões que trocam a OpenAI pela Anthropic.

f) Encaminhar o pedido ao suporte do AutoJur.

g) Cadastrar no cliente fictício um celular controlado pelo escritório e a TAG Agente IA Autorizado, para testar o cliente identificado.

h) Confirmar com a secretária o registro do dia 28/10/2026 da linha de base.

### 13.3  Construção pendente na Etapa 5

a) Tarefas no AutoJur pelo importador e envio do documento recebido ao GED.

b) Degradação: mensagem padrão, fila da equipe e alerta pelo Vigia quando o modelo, o banco ou o servidor falharem.

c) Número de teste do WhatsApp e o caminho real da mensagem.

d) Portão da Etapa 5: bateria completa pelo workflow, com os casos de sistema, e teste de carga do servidor.

### 13.4  Pontos menores de arrumação

a) Corrigido em 30/11/2026, a pedido do curador: a descrição do `REC · Envio · Caixa` no n8n da VPS dizia despublicado até a ordem do curador, embora o workflow esteja publicado desde 27/11/2026; passou a dizer publicado desde 27/11/2026, só como subfluxo, sem mudança em nenhum nó e sem nova publicação.

b) Corrigido em 30/11/2026, a pedido do curador: o quadro de etapas do roteiro passo a passo mostrava a Etapa 5 como em preparação desde 17/11/2026; passou a em andamento desde 18/11/2026, e a situação no cabeçalho do roteiro, que ainda dava a caixa de atendimento como não publicada, foi atualizada (roteiro, versão 0.42).

c) Em aberto, para decisão do curador: a chave da bateria da Anthropic, guardada como variável do ambiente de desenvolvimento, continua em uso; o registro da comparação de modelos previa revogá-la ou trocá-la depois.
