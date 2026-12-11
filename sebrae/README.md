# Sebrae: relatório e pagamento de consultoria credenciada

Automatiza o ciclo de cada parcela de uma carta contrato Sebrae/SC, menos as assinaturas e a emissão da NF:

```
relatório ──► assinatura (ZapSign, manual) ──► FOCO no Salesforce ──► SE Suite ──► aprovação Sebrae
                                                                                   │
                     pagamento ◄── inserir NF no SE Suite ◄── NF na pasta 4-nf ◄────┘
```

| Peça | O que faz | Estado |
|---|---|---|
| `skill/SKILL.md` | O agente junta evidências do período (Agenda, Gmail, Notion, Drive) e escreve o `atividades.json` | pronto |
| `sebrae.py relatorio` | Gera o .docx no layout do modelo Sebrae e valida horas e campos | pronto |
| `sebrae.py preparar` / `status` / `marcar` | Organiza as pastas e mostra o próximo passo e os prazos de cada parcela | pronto |
| `sebrae.py robo` | Abre o navegador, espera tu logar e apertar ▶, registra a interação no FOCO (Salesforce), baixa o relatório de interação e preenche o SE Suite | **falta mapear as telas** |

## Pastas

Nada de dado pessoal fica neste repositório. Tudo fica em `~/Sebrae` (ou na variável `SEBRAE_PASTA`):

```
~/Sebrae/
  config.json                    URLs do SE Suite e do Salesforce (criado no 1º uso)
  _modelo/                       solta aqui um .docx de relatório antigo: o logo é tirado dele
  SC0000000000 - Cliente/        uma pasta por carta contrato
    contrato.json                ver exemplo/contrato.json
    Carta contrato.pdf
    Parcela 01 - venc 12-08-2026/
      atividades.json            ver exemplo/atividades.json
      status.json
      1-relatorio/               .docx (e .pdf) gerados
      2-assinado/                ← tu solta o PDF assinado do ZapSign
      3-foco/                    relatório de interação, baixado do FOCO pelo robô
      4-nf/                      ← tu solta a NF depois da aprovação
```

## Instalar (Mac)

```bash
cd sebrae
python3 -m pip install -r requirements.txt
```

O robô usa o Google Chrome já instalado. Se não tiver Chrome: `python3 -m playwright install chromium`.

## Uso

```bash
python3 sebrae.py preparar "~/Sebrae/SC0000000000 - Cliente"    # 1x por contrato
python3 sebrae.py status                                         # o que fazer agora
python3 sebrae.py relatorio "<pasta da parcela>" --pdf           # depois do atividades.json
python3 sebrae.py robo "<pasta da parcela>"                      # envio / inserir NF
python3 sebrae.py marcar "<pasta da parcela>" aprovado           # quando o Sebrae aprovar
```

`status` sinaliza **ATRASADO** quando passa de 10 dias corridos do vencimento sem envio, e avisa quando o
sistema de NF está fechado (do dia 26 ao fim do mês), como manda a carta contrato.

## Robô: como funciona o login

1. `robo` abre o Chrome com um perfil próprio (`~/.sebrae-robo/perfil`).
2. Tu loga normalmente, inclusive no 2FA. A sessão fica salva pras próximas vezes.
3. Aparece um botão verde **▶ Play** no canto da página. Tu clica e o robô segue.
4. Antes de cada envio ele para de novo e mostra **▶ Enviar** pra tu conferir.

Pra mapear as telas: `python3 sebrae.py gravar se_suite` (ou `salesforce`). Faz o caminho uma vez com o
gravador ligado e manda o código gerado. Ele vira as funções `sesuite_*` / `salesforce_*` em `robo.py`.
