# 07 · Memória, cadência e lista completa do backend

> Análise de 11/12/2026. Complementa o plano (`06-plano-construcao-fluxo.md`). Nada aqui foi executado ainda.

## 1. Memória: o que o agente já tem

Lido no `REC · Agente · Núcleo` e nas migrações 0007 a 0010 do banco.

| Camada | Existe? | Como funciona |
|---|---|---|
| Memória da conversa em curso | ✅ | `recepcao.sessao.historico_modelo` guarda a conversa inteira no formato da API (falas, chamadas de ferramenta e raciocínio). O modelo recebe tudo a cada turno, com cache nas instruções e no histórico. |
| Registro de tudo | ✅ | `recepcao.mensagem` (cada mensagem), `recepcao.turno` (cada resposta, com custo e versões) e `recepcao.ferramenta_chamada`. |
| Registros de negócio | ✅ | `triagem`, `solicitacao`, `pre_agendamento`, `documento`, todos com protocolo. |
| Memória entre conversas | ❌ | A sessão encerra por inatividade. Na conversa seguinte o agente começa do zero: não sabe que a pessoa já fez triagem, que tem horário pendente ou que mandou documento. |
| Controle de tamanho do histórico | ❌ | Não há resumo nem corte. Hoje não é problema (janela de 1M e sessão curta), mas não tem trava. |
| Rotina de guarda e anonimização (LGPD) | ❌ | Os prazos estão aprovados; a rotina não foi construída. |

## 2. O jeito sólido de fazer (pesquisa)

- A Anthropic trata o contexto como recurso limitado e recomenda três técnicas que se somam: limpar resultados antigos de ferramenta, compactar quando a conversa se aproxima do limite, e **memória fora da janela** para o que precisa sobreviver entre sessões.
- Em produção, o padrão é memória **em camadas**: contexto recente, resumo, e fatos estruturados. Resumo sozinho deriva e perde detalhe; funciona quando apoiado em fatos precisos.
- Memória precisa de curadoria: instrução temporária e suposição não verificada ficam fora.

Para um escritório de advocacia, a conclusão é: **memória escrita por código, a partir dos registros que já existem, e não anotações livres do modelo.** É o mesmo princípio que o projeto já usa ("autorização em código") e respeita a LGPD, porque só entra o que já está protocolado.

## 3. Estrutura proposta

1. **Conversa em curso** — fica como está.
2. **Ficha do contato (nova)** — montada por código a cada nova conversa, por `contato_externo`:
   - nome informado e perfil (cliente ou novo contato);
   - última triagem: protocolo, área, data;
   - pedidos em aberto e situação (registrado, tarefa criada);
   - pré-agendamento: data, hora, advogado, situação (pendente, confirmado);
   - documentos já recebidos;
   - se a última conversa terminou com humano, e por quê;
   - resumo de 2 a 4 linhas da última conversa, gerado no encerramento da sessão.
   Nunca entram CPF, dados bancários, senha ou dado sensível.
3. **Arquivo completo** — as tabelas `mensagem` e `turno` já são o histórico integral; servem de base para a interface depois.
4. **Fonte da verdade** — o AutoJur. A memória do agente nunca substitui o cadastro.

**Como a ficha chega ao modelo:**
- Caminho limpo: o Núcleo ganha um campo `memoria_do_contato` no contexto do turno. Depende do repositório do Dr. Fábio.
- Caminho provisório, sem tocar no Núcleo: a entrada do WhatsApp grava a ficha como primeira mensagem da sessão, com origem `sistema` (valor que a tabela já aceita) e marcada como nota interna. O modelo a lê como dado, não como instrução.

**Compactação:** não ligar agora. Colocar só um alerta quando uma sessão passar de um tamanho definido; se acontecer, ligar a compactação do lado da API (muda o Núcleo).

## 4. Cadência: esperar o cliente terminar de digitar

O que já existe no desenho do agente e vou repetir na entrada do WhatsApp:
- **Janela de silêncio** (10 s): cada mensagem nova reinicia a espera; só a última execução segue.
- **Trava por conversa**: duas execuções nunca respondem a mesma conversa.
- **Nova rodada**: o que chegou durante a resposta é respondido em seguida.

O que dá para somar:
- **"Digitando…" do cliente**: a Evolution tem o evento de presença (`composing` / `paused`). Enquanto o cliente digita, a espera se estende, com teto de 45 a 60 s. Precisa confirmar no teste se o evento chega para todo contato; se não chegar, fica só a janela.
- **"Digitando…" do agente**: mostrar presença antes de responder e não responder instantâneo.
- **Resposta em partes**: quebrar a resposta em até 2 ou 3 mensagens com pausa curta. Pela Evolution não há custo por mensagem.
- **Retomada**: se o cliente some no meio da triagem, um único lembrete depois de algumas horas, só em conversa que ele iniciou.
- **Lembrete de atendimento**: mensagem na véspera do horário confirmado.

Retomada e lembrete são mensagens que o agente inicia. Em conexão não oficial isso aumenta o risco de bloqueio, e a regra "sem captação" do projeto pede aval do Dr. Fábio.

## 5. Lista completa do backend (uma linha por item)

**A. Você me passa**
1. Números de teste com DDD.
2. Número interno para alertas.
3. HTTPS no servidor da Evolution.
4. Tabela de datas de nascimento: código da pessoa no AutoJur, CPF, nome, data de nascimento.
5. Se der, na mesma tabela ou em outra: código da pasta e código do cliente principal.
6. Nome exato do tipo de pasta "prospecção" no AutoJur.

**B. Canal WhatsApp**
7. Entrada e saída pela Evolution, só números de teste.
8. Segredo no webhook e lista de números liberados.
9. Chave geral de desligar o agente.
10. Ignorar grupo, status, figurinha, reação, localização, contato e mensagem apagada.
11. Tratar número no formato novo do WhatsApp (`@lid`) para achar o telefone.
12. Descartar mensagem repetida.
13. Humano assumiu: resposta pelo celular do escritório cala o agente.
14. Comando da equipe para pausar e devolver a conversa ao agente.
15. Limite de respostas por contato por hora, contra laço com outro robô.
16. Vigia da conexão: avisar se o WhatsApp desconectar.
17. Nova tentativa quando o envio falhar.

**C. Cadência**
18. Janela de silêncio, trava por conversa e nova rodada.
19. Estender a espera enquanto o cliente digita.
20. "Digitando…" do agente e resposta em partes.
21. Retomada única quando o cliente some.
22. Lembrete na véspera do atendimento.

**D. Memória**
23. Ficha do contato montada por código a cada conversa.
24. Resumo da conversa no encerramento da sessão.
25. Entrega da ficha ao modelo (provisória pela entrada; definitiva pelo Núcleo).
26. Alerta de sessão grande demais.
27. Rotina de guarda e anonimização nos prazos da LGPD.

**E. Arquivos e áudio**
28. Gravar arquivo recebido com identificador que o agente enxerga.
29. Áudio: transcrever ou pedir que escreva (decisão).
30. Limite de tamanho e tipos aceitos.

**F. Entrega ao AutoJur**
31. Credencial do AutoJur na VPS.
32. Tarefa do pedido para o advogado ou a Cristiane.
33. Documento anexado à tarefa.
34. Prospecção: pessoa, pasta e tarefa para a Cristiane.
35. Conferir telefone antes de criar pessoa, contra duplicado.
36. Agendamento: tarefa com Confirmar/Recusar, agenda do advogado, aviso ao cliente.
37. Transferência para humano: tarefa com o resumo da conversa.
38. Marcar no banco o que já foi entregue e repetir o que falhou.

**G. Identidade e consulta de processo**
39. Carregar a tabela de nascimentos no banco, em tabela própria.
40. Ajustar a função de conferência de identidade para ler essa tabela.
41. Ligar pasta ao cliente (tabela do item 5 ou suporte do AutoJur).
42. Consulta de movimentações no painel do AutoJur e cópia para o banco.
43. Ferramenta de "ver movimentação" e regra do que pode ser mostrado.

**H. Segurança e operação**
44. Vigia de erro com aviso interno e mensagem padrão ao cliente.
45. Tempo máximo de execução no cérebro do agente.
46. Guardar o histórico de execuções na VPS.
47. Alerta de erro nos 3 workflows do Cloud que estão sem.
48. Conferir o teto de R$ 500 por mês na Anthropic.
49. Resumo diário: conversas, transferências, custo e erros.
50. Trocar a chave da Evolution depois do HTTPS.

**I. Texto e regras (Dr. Fábio)**
51. Pergunta "dúvida ou necessidade" e aviso de consulta cobrada.
52. Fala do pré-agendamento e da sala de reuniões.
53. Agendamento para cliente existente.
54. Como o agente trata arquivo e áudio.
55. Campo de memória do contato no contexto.
56. Aval para retomada e lembrete.
57. Registro das mudanças: Evolution no lugar do Chatwoot; criação de pessoa e pasta.

**J. Antes de abrir a cliente real**
58. Política de privacidade e termo de uso de IA publicados.
59. Os 8 testes ponta a ponta do plano, mais: memória entre duas conversas, mensagens picadas, áudio, queda da conexão.
60. Abertura gradual: contatos novos primeiro, clientes depois.

**K. Depois**
61. Interface: conversas por contato, fila da equipe, painel.
62. Limpar o Chatwoot do fluxo.

## Fontes
- Anthropic — Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Anthropic Cookbook — Context engineering tools: https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools
- Redis — Long-term memory architectures for AI agents: https://redis.io/blog/long-term-memory-architectures-ai-agents
- Oracle — Which agent memory approach is best for long conversations: https://blogs.oracle.com/developers/which-agent-memory-approach-is-best-for-long-conversations
- JetBrains — Long-term memory in AI agents: https://www.jetbrains.com/pages/ai-agents/building/long-term-memory/
- n8n — Debounce and buffer WhatsApp AI replies: https://n8n.io/workflows/19116-debounce-and-buffer-whatsapp-ai-replies-with-redis-and-google-gemini/
- n8n community — WhatsApp debounce flow: https://community.n8n.io/t/whatsapp-debounce-flow-combine-multiple-rapid-messages-into-one-ai-response-using-redis-n8n/225494
