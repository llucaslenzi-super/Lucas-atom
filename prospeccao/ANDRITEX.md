# Andritex — segunda marca na mesma instalação

Uma instalação, duas marcas. A Andritex não é uma cópia do sistema: é a
mesma VM, as mesmas Data Tables, a mesma ponte e a mesma base de 28,4
milhões de empresas, com uma tela própria pendurada por cima.

**Nada na VM mudou.** O commit inteiro é n8n e página.

## Onde fica

| | Missner | Andritex |
|---|---|---|
| tela | `/webhook/prospeccao` | `/webhook/andritex` |
| API | `/webhook/prospeccao-api` | `/webhook/andritex-api` |
| download | `/webhook/prospeccao-baixar` | o mesmo |
| menus | `/webhook/prospeccao-opcoes` | o mesmo |
| workflows | `Prospecção · …` (6) | `Andritex · App`, `Andritex · API` |
| senha | `APP_SENHA` | `APP_SENHA_ANDRITEX` |
| tela guardada em | `prospeccao_ui`, slug `app` | `prospeccao_ui`, slug `app-andritex` |

Os dois webhooks compartilhados são de propósito. `baixar` já era público
por desenho — a chave do arquivo **é** a credencial do download, e isso
não mudou. `opcoes` serve 885 KB de municípios e CNAEs do país, dado
público: compartilhar faz o cache do navegador valer para as duas telas
em vez de duplicar a execução. Nenhum dos dois tem nome de marca na URL.

## O que separa as marcas

**A coluna `marca` no pedido.** A Andritex grava `andritex`; as linhas da
Missner são anteriores à coluna e ficaram vazias. `neq` casa com coluna
vazia — medido na instância —, então a original se identifica por
exclusão e nenhuma linha antiga precisou ser reescrita.

> Na **terceira** marca isso muda: a exclusão vira duas condições, e isso
> não foi medido. O certo, ali, é gravar `missner` nas linhas antigas e
> passar a original para igualdade também. Está escrito no código, em
> `n8n/publicar.py`, na linha do `ORIGINAL`.

**O prefixo no nome do cliente.** O registro de "entregou, não volta" da
VM é por nome de cliente, e as marcas dividem esse registro. Sem prefixo,
um "Fulano" da Andritex e um "Fulano" da Missner seriam o mesmo cliente e
roubariam empresas um do outro. A ponte trata cliente como texto opaco,
então `andritex:Fulano` já é outro cliente para ela, sem nenhuma mudança
na VM. O prefixo é chave interna: na tela ele não aparece.

**Senha por marca, e chave de navegador por marca.** As duas telas moram
no mesmo domínio, então dividem o `sessionStorage`: `andritex.rascunho` e
`andritex.senha`, separados de `missner.*`.

## A identidade

Medida do logotipo que o cliente mandou, pixel a pixel:

| | medido no logotipo |
|---|---|
| `--navy` | `#24304a` — a tinta de "ANDRI" |
| `--salmao` | `#4fb0c8` — o quadrado do símbolo |
| assinatura | "Tradição e Tecnologia na Confecção Têxtil" |

O `--peri`, que é o acento em texto, é **derivado**: o ciano do símbolo dá
2,2:1 sobre branco e é ilegível em corpo pequeno, então saiu escurecido
para `#1f7a93`. O que é medido e o que é derivado está marcado linha a
linha em `marcas.py`.

O wordmark é o arquivo real em máscara de alfa. O cinza do "TEX" virou
alfa parcial, então as duas tintas do logotipo sobrevivem em navy sobre
claro **e** em branco sobre navy, com um arquivo só. Sem Playfair: a voz
do logotipo é sans técnica, e a fonte nem é baixada na tela dela.

## Como publicar

```bash
export N8N_JWT=...  APP_SENHA_ANDRITEX=...  PONTE_TOKEN=...
cd prospeccao/n8n
python3 subir.py --marca andritex          # a tela, para a Data Table
MARCA=andritex python3 publicar.py         # App e API
```

Sem `MARCA`, tudo roda para a Missner, e a saída dela é idêntica à de
antes desta camada existir — é o que o teste
`test_a_pagina_da_original_nao_muda` guarda.

## Para pendurar a terceira marca

1. uma entrada em `prospeccao/marcas.py`
2. o PNG do wordmark em `prospeccao/web/`
3. ler a nota sobre `ORIGINAL` acima e fazer o que ela manda
4. `python3 -m pytest testes/test_marcas.py` — o contraste e o isolamento
   são medidos, não julgados
5. `subir.py` e `publicar.py` com `MARCA=` da nova
