# Plano

## Como funciona cada parcela

| # | Quem | O quê |
|---|---|---|
| 1 | Agente | Gera o relatório a partir da agenda, do Gmail e do Notion do período. Tu confere e aprova. |
| 2 | Tu | Assina no ZapSign (tu e o cliente) e solta o PDF em `2-assinado/`. |
| 3 | Robô | Abre o Chrome. Tu loga e aperta ▶. |
| 4 | Robô | Marca no Salesforce, para pra conferir, ▶. |
| 5 | Robô | Abre o processo no SE Suite, anexa o relatório assinado, para pra conferir, ▶ envia. |
| 6 | Sebrae | Aprova. |
| 7 | Tu | Emite a NF e solta em `3-nf/` (entre o dia 1 e o dia 25). |
| 8 | Robô | Login + ▶, insere a NF no SE Suite, para pra conferir, ▶ devolve. |
| 9 | — | Pagamento em até 30 dias. |

## Plano do robô (Salesforce + SE Suite)

### A. Captura: tu, uns 15 minutos
- Gravar a tela (Cmd+Shift+5) fazendo uma vez:
  1. **Salesforce:** login → achar o cliente ou contrato → marcar → tela salva.
  2. **SE Suite, envio:** login → abrir o processo de pagamento → preencher → anexar → enviar.
  3. **SE Suite, NF:** achar o processo aprovado → anexar a NF → devolver. Pode ficar pra quando houver um processo aprovado.
- Mandar os links de login dos dois.

### B. Roteiro: eu → tu confere
- Tiro os quadros do vídeo e monto uma tabela **passo → tela → campo → o que vai nele → botão**.
- Cada valor vem de um lugar conhecido: `contrato.json`, `atividades.json`, valor fixo ou o arquivo da pasta.
- Tu confere a tabela antes de eu escrever o código.

### C. Construção: eu
- As 3 funções de `robo.py`: `salesforce_marcar`, `sesuite_enviar_relatorio`, `sesuite_inserir_nf`.
- Campos e botões achados **pelo texto que aparece na tela**, não pela posição, pra aguentar pequenas mudanças de layout.
- **Modo ensaio:** preenche tudo mas não clica em salvar nem em enviar.
- No fim de cada etapa o robô tira um **print da tela** e salva na pasta da parcela, como comprovante.
- Se a tela não for a esperada, o robô **para, tira print e avisa**. Nunca chuta.
- Se o login cair no meio, ele volta a pedir login + ▶.

### D. Teste no teu Mac: nós dois
1. Instalar: `python3 -m pip install -r requirements.txt`.
2. Rodar em **modo ensaio** e conferir se preencheu tudo certo.
3. Rodar de verdade na próxima parcela real, conferindo em cada ▶.
4. Ajustar o que aparecer.

### E. Uso no dia a dia
- `python3 sebrae.py status` mostra o que fazer, e `python3 sebrae.py robo "<pasta da parcela>"` executa.
- Quando o Sebrae mudar alguma tela, o robô para com print do erro. Tu me manda e eu ajusto.

### Pontos de atenção
- **2FA:** sempre feito por ti no início. A sessão fica salva no perfil do robô.
- **SE Suite:** costuma usar telas dentro de telas (iframes). O robô trata isso.
- **Política de TI do Sebrae (cláusula IX da carta):** o robô roda no teu Mac, com o teu login, e tu aprova cada envio.

## Fases

| Fase | O quê | Status |
|---|---|---|
| 1 | Relatório, pastas, painel e robô com login + ▶ | ✅ pronto |
| 2 | Robô do Salesforce e do SE Suite (plano acima) | ⏳ esperando a captura (A) |
| 3 | Avisos de prazo e de aprovação pelo n8n | ⏳ precisa de um print do e-mail de aprovação do SE Suite |
| 4 | Ficha do contrato criada direto do PDF da carta | ⏳ |
| 5 (opcional) | Mandar pro ZapSign automático | depois |
