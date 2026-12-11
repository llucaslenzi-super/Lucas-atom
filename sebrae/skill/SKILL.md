---
name: sebrae-relatorio
description: Use quando pedirem "relatório Sebrae", "/sebrae-relatorio", "gera o relatório da parcela", "relatório de consultoria do Sebrae". Monta o atividades.json de uma parcela de consultoria credenciada Sebrae/SC a partir das evidências do período (Google Agenda, Gmail, Notion, Drive) e gera o .docx no modelo oficial com `python sebrae.py relatorio`. Nunca inventa atividade: só entra o que tem evidência.
---

# Relatório de consultoria Sebrae/SC

Entrada: a pasta da parcela (`~/Sebrae/<contrato>/Parcela NN - venc dd-mm-aaaa/`).
Se o usuário não disser qual, rode `python sebrae.py status` e pergunte.

## 1. Ler o contexto
- `../contrato.json`: cliente (nome, empresa, e-mail, domínio do e-mail) e a parcela (período, horas).
- `atividades.json` da parcela: período e `horas_previstas`.
- Relatórios de parcelas anteriores (`../Parcela */1-relatorio/*.docx`): para manter o tom e
  **não repetir** atividade de período anterior.

## 2. Juntar evidências do período (só dentro de periodo_inicio..periodo_fim)
- **Google Agenda**: eventos com o cliente (convidado com o domínio do cliente ou nome da empresa no título).
  A duração do evento é a melhor fonte de horas.
- **Gmail**: conversas com o domínio do cliente (entregas, envio de material, dúvidas atendidas).
- **Notion / Drive**: páginas, bases e arquivos do cliente criados ou editados no período.
- O que o usuário contar no chat também é evidência. Anote como "relato do consultor".

## 3. Escrever o atividades.json
- 4 a 6 atividades, cada uma com `titulo`, `horas`, `descricao` e `evidencias` (lista curta:
  "Agenda 15/10 14h–16h: reunião de alinhamento", "E-mail 20/10: envio do checklist").
- A soma das horas = `horas_previstas`. Horas de reunião vêm da agenda; o resto o usuário confirma.
- `introducao`: 1 parágrafo, 3ª pessoa ("Nesta etapa a consultoria..."), citando o total de horas.
- `descricao`: 2 ou 3 frases, 3ª pessoa, no mesmo estilo dos relatórios anteriores, sempre
  amarrada ao objeto da carta contrato.
- `data`: data de emissão do relatório (padrão: hoje).
- **Nunca invente** atividade, reunião ou entrega. Se faltar evidência pra fechar as horas, pare e
  pergunte ao usuário o que foi feito, em vez de inflar o texto.

## 4. Revisão e geração
1. Mostre ao usuário a tabela atividade / horas / evidências e espere o ok.
2. Salve o `atividades.json` e rode, na pasta do código:
   `python sebrae.py relatorio "<pasta da parcela>" --pdf`
3. Passe adiante os avisos que o script imprimir (⚠) e diga o próximo passo: assinar no ZapSign e
   soltar o PDF assinado em `2-assinado/`.
