# Prompt — clonar o Agente de Prospecção em private label

Copie este arquivo inteiro para uma sessão nova do Claude Code, preencha o
bloco **PARÂMETROS** e mande rodar.

---

## O que você vai fazer

Criar uma cópia completa e independente do Agente de Prospecção Nacional que
hoje roda com a marca **Missner**, para uma segunda marca, com estas duas
regras absolutas:

1. **Nada do Missner pode ser alterado.** Nem um arquivo, nem um workflow,
   nem uma linha de Data Table, nem um serviço na VM. A auditoria final tem
   de provar isso com impressão digital antes e depois.
2. **A cópia tem de ser 100% igual em comportamento.** Só muda marca, nomes
   e endereços. A auditoria tem de provar isso com `diff` byte a byte.

Você é responsável por provar as duas coisas, não por afirmá-las.

---

## PARÂMETROS — preencher antes de começar

```
MARCA_NOME          = ..............  # "Acme" — como aparece na tela
MARCA_SLUG          = ..............  # "acme" — minúsculo, sem acento, [a-z0-9-]
MARCA_TAGLINE       = ..............  # a frase sob o nome, se houver
MARCA_LOGO          = ..............  # caminho de um PNG/SVG do logotipo
MARCA_COR_PRINCIPAL = #......        # a cor escura, de cabeçalho e botão
MARCA_COR_APOIO     = #......        # o acento claro
MARCA_COR_SECUNDARIA= #......        # o acento médio, para foco e links
APP_SENHA           = ..............  # a senha da tela; gere uma nova.
                                      # É este o nome que n8n/publicar.py lê
                                      # do ambiente — não inverta para SENHA_APP
N8N_PROJETO         = ..............  # projeto novo na MESMA instância Atom
PORTA_API           = ..............  # 8081 — a do Missner é 8080, não repita
EMPRESAQUI_TOKEN    = ..............  # pode ser o mesmo ou outro; ver AVISOS
APIFY_TOKEN         = ..............  # idem
```

---

## A estrutura real que você está copiando

Medida no sistema em produção, não de memória.

### Repositório — `prospeccao/`, 33 arquivos

```
cnpj/         a biblioteca: base, consulta, enriquecimento, exportação
  carregar.py   463   monta o índice da Receita a partir de Parquet
  buscar.py     315   a consulta: filtros, exclusão/marcação de entregues
  empresaqui.py 424   o cliente da API de CNPJ, com cache e 1 req/s
  apify.py      373   Google Maps e Instagram, com teto de custo
  entregues.py  274   o registro por cliente — o arquivo irreversível
  exportar.py   384   xlsx, csv, pdf e o layout de importação
  colunas.py    194   a ordem e os rótulos das 78 colunas
  opcoes.py      99   as listas dos menus, tiradas da base
  setores.py    102   os 87 nomes de setor do CNAE (IBGE)
  config.py      46   caminhos e tokens, todos de variável de ambiente
  layout.py     132   o layout do PDF
  __main__.py   342   a linha de comando
servico/      os três processos
  worker.py     196   consome a fila, consulta, enriquece, escreve
  ponte.py      573   o ÚNICO que fala com o n8n; só chamadas de saída
  fila.py       366   a fila em SQLite: pedidos, fatias, estados
  api.py        248   FastAPI em 127.0.0.1, para linha de comando
web/          a interface
  app.html     1451   uma página, quatro telas
  estilo.css    653   os tokens visuais
  marca.png      --   o logotipo em máscara
  montar.py      36   junta os três numa página só
n8n/          os workflows como código
  publicar.py   514   os seis workflows, idempotentes
  atom.py        45   cliente da API do n8n, preso a uma instância
testes/
  test_pipeline.py 2281  97 testes
  auditar.py        230  52 sabotagens
infra/
  instalar.sh    217   a VM inteira, já parametrizada por SLUG
```

### VM — uma máquina no GCP, Ubuntu 24.04, 1 GB de RAM, disco de 13,5 GB

```
/opt/misner/
  repo/           o checkout, SOMENTE LEITURA para os serviços
  venv/
  dados/          cnpj.duckdb (~1 GB), jobs.sqlite, entregues.duckdb
  saida/          as listas geradas
  tmp/
/etc/misner.env   modo 600, dono root. O que o instalador escreve:
                  EMPRESAQUI_TOKEN  APIFY_TOKEN  API_TOKEN  PONTE_TOKEN
                  N8N_JWT  CNPJ_DADOS  CNPJ_SAIDA
                  E o que ele NÃO escreve, mas o código lê com padrão:
                  N8N_BASE  N8N_TABELA_PEDIDOS  N8N_TABELA_ENTREGUES
                  N8N_TABELA_OPCOES  DUCKDB_TMP  PONTE_INTERVALO  PONTE_PULSO
```

Serviços e temporizadores (`systemd`, todos prefixados pelo SLUG):

| unidade | o que faz |
|---|---|
| `misner-api.service` | FastAPI em `127.0.0.1:8080` |
| `misner-worker.service` | consome a fila |
| `misner-ponte.service` | ciclo de 60 s, pulso de 15 s |
| `misner-base.service` + `.timer` | carga da base, dia 5 às 03:00 |
| `misner-copia.service` + `.timer` | cópia do registro, diária às 02:20 |
| `misner-limpeza.service` + `.timer` | limpeza, domingo às 03:40 |

Endurecimento em todas: `ProtectSystem=strict`, `ProtectHome=yes`,
`NoNewPrivileges=yes`, `PrivateTmp=yes`, e `ReadWritePaths` apenas em
`dados`, `saida` e `tmp`. **O repositório é somente leitura para os
serviços** — isso já pegou um defeito de verdade em produção.

### n8n — instância Atom, projeto `Missner`

Seis workflows, todos ativos:

| workflow | caminho | tabelas que usa |
|---|---|---|
| `Prospecção · App` | `GET /webhook/prospeccao` | `ui` |
| `Prospecção · API` | `POST /webhook/prospeccao-api` | `pedidos`, `listas`, `entregues`, `arquivos` |
| `Prospecção · Opções` | `GET /webhook/prospeccao-opcoes` | `opcoes` |
| `Prospecção · Guardar` | `POST /webhook/prospeccao-guardar` | `arquivos`, `listas` |
| `Prospecção · Baixar` | `GET /webhook/prospeccao-baixar?c=` | `arquivos` |
| `Prospecção · Limpar` | agendado, 04:00 | as quatro |

Seis Data Tables:

| tabela | colunas | para quê |
|---|---|---|
| `prospeccao_ui` | 3 | o HTML da página |
| `prospeccao_pedidos` | 15 | a fila que a VM lê |
| `prospeccao_listas` | 10 | índice leve do que ficou pronto |
| `prospeccao_arquivos` | 5 | os arquivos em base64 |
| `prospeccao_entregues` | 5 | espelho do registro, para a busca |
| `prospeccao_opcoes` | 2 | municípios, CNAEs, setores e a matriz |

**Cota:** todas as Data Tables de uma instância n8n Cloud dividem **50 MB**.
Hoje a instância inteira usa 6,9 MB, dos quais 1,5 MB é prospecção. Uma
segunda marca acrescenta cerca de 1,5 MB, com os 892 KB de `opcoes` sendo
a maior parte. Cabe, mas **meça antes e depois** e registre no relatório.

---

## A decisão de arquitetura, e por que ela é assim

Você vai **bifurcar**, não parametrizar.

Parametrizar — um código só, marca vinda de variável de ambiente — é melhor
engenharia e evita divergência. Mas exige editar os arquivos do Missner, e a
regra 1 proíbe. Então: cópia, com a marca **isolada num arquivo só**, para
que a diferença entre as duas árvores seja pequena, legível e auditável.

**O custo disso, dito agora:** a partir de hoje são dois códigos. Todo
conserto precisa ser aplicado duas vezes, e a auditoria de igualdade vai
acusar quando alguém esquecer. Isso é uma consequência da regra, não um
defeito do plano.

---

## Execução

### Bloco 1 — a cópia e o isolamento da marca

1. Crie o branch `private-label/MARCA_SLUG` a partir do branch de produção
   do Missner. **Não faça merge de volta, nunca.**
2. Copie `prospeccao/` para `prospeccao-MARCA_SLUG/`. O Missner continua
   onde está, intocado.
3. Crie `prospeccao-MARCA_SLUG/marca.py` com **todos** os valores de marca:
   nome, tagline, slug, as três cores, caminho do logotipo, prefixo das
   tabelas, prefixo dos caminhos de webhook e o prefixo das chaves de
   `sessionStorage`.
4. Troque, na cópia e só nela, os pontos listados abaixo. Esta lista saiu de
   `grep -rli "missner\|misner"` na árvore de produção — são **dez arquivos
   de código, três de documentação e o logotipo**. Confira a lista rodando o
   mesmo `grep` antes de começar: se ela tiver mudado, a sua é a que vale.

```
web/app.html             título da aba, e as chaves missner.rascunho e
                         missner.senha do sessionStorage
web/estilo.css           o comentário da identidade, o token --marca e o
                         nome do wordmark
web/montar.py            o comentário do wordmark
web/marca.png            SUBSTITUIR pelo logotipo da marca nova
servico/api.py           o título da API
servico/worker.py        a menção a /etc/misner.env na mensagem de erro
cnpj/carregar.py:262     o User-Agent da descarga da base da Receita
n8n/atom.py              o nome do projeto
n8n/publicar.py          nomes dos workflows, caminhos de webhook e nomes
                         de tabela
infra/instalar.sh        SLUG, e só ele — todo o resto é derivado dele
testes/test_pipeline.py  uma menção em comentário
COMO-USAR.md · IDV-MISNER.md · PADRAO-N8N.md   a documentação
```

O `User-Agent` do `carregar.py` é o tipo de linha que passa despercebida:
não aparece na tela, não quebra teste, e sai identificando a marca errada
para o servidor da Receita. Foi exatamente o que escapou da primeira versão
deste prompt — a auditoria dele é que pegou.

**Atenção, e isto é armadilha de verdade:** as duas marcas vão ser servidas
pela **mesma origem** (`atomtecnologia.app.n8n.cloud`). As chaves de
`sessionStorage` e os caminhos de webhook **têm de diferir**, senão uma
marca lê o rascunho e a senha da outra.

### Bloco 2 — o lado do n8n

5. Crie o projeto novo na **mesma instância Atom**. Não use as ferramentas
   MCP de n8n desta sessão se elas apontarem para outra instância: use a API
   REST com o JWT, e confirme o host antes de cada escrita.
6. Crie as seis Data Tables com o prefixo novo e **exatamente as mesmas
   colunas e tipos**. Compare coluna a coluna com as do Missner e mostre a
   comparação.
7. Publique os seis workflows com `n8n/publicar.py` da cópia. Ele é
   idempotente e já transfere para o projeto certo — Data Table é por
   projeto, e sem a transferência o nó não acha a tabela.
8. Confira que **nenhum** workflow do Missner foi tocado: compare o
   `versionId` e o `updatedAt` de cada um, antes e depois.

### ⛔ O passo que, esquecido, faz a cópia escrever DENTRO do Missner

Leia antes do Bloco 3. Isto não é um detalhe de configuração.

`servico/ponte.py` tem os identificadores das Data Tables **do Missner**
embutidos como valor padrão:

```python
TABELA_PEDIDOS   = os.environ.get("N8N_TABELA_PEDIDOS",   "7xKe4gdNqDX4SKEC")
TABELA_ENTREGUES = os.environ.get("N8N_TABELA_ENTREGUES", "Eq3UO4lZqR7Ev2ML")
TABELA_OPCOES    = os.environ.get("N8N_TABELA_OPCOES",    "AUKYz30URdF0WFua")
```

E o `infra/instalar.sh` **não escreve nenhuma das três** no arquivo de
ambiente — elas nunca precisaram existir, porque só havia uma marca.

Se a cópia subir sem elas, a ponte da marca nova vai ler a fila do Missner,
gravar no registro de entregues do Missner e republicar os menus do Missner.
Não dá erro. Não aparece na tela. Só corrompe o registro do cliente do outro,
que é o único dado irreversível deste sistema.

**Obrigatório, nesta ordem:**

1. No `instalar.sh` da cópia, escreva as três no `/etc/MARCA_SLUG.env`, com
   os identificadores das tabelas novas.
2. Troque os três padrões do `ponte.py` da cópia pelos novos — cinto e
   suspensório, porque um `EnvironmentFile` que não carregue deixaria o
   padrão valer.
3. **Prove**, antes de ligar o serviço:

```bash
sudo systemd-run --uid=MARCA_SLUG   --property=EnvironmentFile=/etc/MARCA_SLUG.env   --working-directory=/opt/MARCA_SLUG/repo/prospeccao-MARCA_SLUG   --pipe --wait /opt/MARCA_SLUG/venv/bin/python -c   "from servico import ponte; print(ponte.TABELA_PEDIDOS, ponte.TABELA_ENTREGUES, ponte.TABELA_OPCOES)"
```

Os três têm de ser os da marca nova. Se qualquer um sair
`7xKe4gdNqDX4SKEC`, `Eq3UO4lZqR7Ev2ML` ou `AUKYz30URdF0WFua`, **pare**: está
apontando para o Missner.

### Bloco 3 — o lado da VM

9. Rode `infra/instalar.sh` da cópia com `SLUG=MARCA_SLUG`. Ele cria
   `/opt/MARCA_SLUG`, `/etc/MARCA_SLUG.env` e as sete unidades com o prefixo
   novo. **A porta da API precisa mudar** — a do Missner é 8080 e o segundo
   processo não sobe se repetir.
10. **Compartilhe a base da Receita, não copie.** O disco da VM está em
    79,5% de 13,5 GB, e a base tem cerca de 1 GB. Monte o
    `/opt/misner/dados/cnpj.duckdb` em modo leitura para o segundo serviço,
    ou aponte `CNPJ_DADOS` para um diretório que tenha um link para ela.
    A base é idêntica para as duas marcas e é lida, nunca escrita, pelos
    serviços.
11. **Não compartilhe mais nada.** `entregues.duckdb`, `jobs.sqlite` e
    `saida/` têm de ser separados: o registro de "entregou, não volta" é por
    cliente, e dois clientes de marcas diferentes podem ter o mesmo nome.

---

## Auditoria — o que você tem de provar, com saída na tela

Nada disto é opcional, e "eu verifiquei" não conta: mostre o comando e a
saída dele.

### A. O Missner não foi tocado

```
A.1  git status na árvore do Missner → limpo, zero arquivos modificados
A.2  sha256 de cada arquivo de prospeccao/ antes e depois → idênticos
A.3  versionId e updatedAt dos 6 workflows do Missner → inalterados
A.4  contagem de linhas das 6 Data Tables do Missner → inalterada
A.5  systemctl is-active dos 7 serviços misner-* → todos como estavam
A.6  curl nos 4 webhooks do Missner → mesmos códigos de antes
A.7  os três N8N_TABELA_* do processo da cópia → NENHUM é do Missner.
     É a checagem do bloco ⛔; repita aqui, com a saída na tela
A.8  depois do teste de ponta a ponta da cópia, conte de novo as linhas
     das 6 tabelas do Missner → o mesmo número de A.4
```

### B. A cópia é igual

```
B.1  diff -r entre as duas árvores → só os 13 arquivos da lista, mais
     marca.py e marca.png. Qualquer arquivo a mais na lista é erro: ou
     você mudou o que não devia, ou esqueceu de copiar
B.2  a suíte da cópia → 97 testes, todos verdes
B.3  a auditoria de sabotagem da cópia → 52/52 detectadas
B.4  as 6 Data Tables, coluna a coluna → mesmos nomes e tipos
B.5  os 6 workflows, nó a nó → mesma contagem e mesmos tipos de nó
```

### C. A cópia funciona de ponta a ponta

Com dados de verdade, não com teste de mentira:

```
C.1  abrir a tela e entrar
C.2  pedido por filtro de 50 → 1 lista, 3 arquivos, download abre
C.3  a ordem das colunas na planilha → as 12 ditadas, na ordem
C.4  repetir o MESMO filtro para o MESMO cliente → vêm as SEGUINTES,
     não as mesmas marcadas
C.5  pedido por planilha → o arquivo manda no total
C.6  cancelar no meio → para o que falta, preserva o que ficou pronto
C.7  a lista abre em tela cheia e NÃO fecha sozinha depois de 15 s
C.8  os menus de estado, cidade e atividade carregam das opções da VM
```

### D. As duas não se misturam

Este bloco é o que separa um clone de um problema:

```
D.1  entregar a MESMA empresa para um cliente de cada marca → as duas
     recebem; o registro de uma não vê o da outra
D.2  abrir as duas telas no mesmo navegador → a senha e o rascunho de uma
     não aparecem na outra
D.3  derrubar o serviço de uma marca → a outra continua entregando
D.4  cota de Data Table da instância, antes e depois → o número medido
```

---

## AVISOS — leia antes de começar

**Os tokens de EmpresAqui e Apify.** Se as duas marcas usarem o mesmo token
da EmpresAqui, elas dividem o mesmo limite de 1 requisição por segundo e a
mesma cota — e uma pesquisa grande de uma trava a outra. Decida isto
explicitamente e registre a decisão. Gerar um token novo no painel da
EmpresAqui **invalida o anterior na hora**; isso já derrubou a produção uma
vez.

**O disco da VM.** 79,5% de 13,5 GB em uso. Uma segunda instalação com base
própria não cabe com folga. Compartilhe a base e meça o disco antes e depois.

**A memória da VM.** 1 GB, dividido hoje entre três processos; os limites do
DuckDB já foram calibrados para isso (12% por processo de serviço). Com seis
processos, **recalibre ou use outra VM** — e meça, não estime. O estouro de
memória nessa máquina já aconteceu.

**O sandbox do n8n.** A página é servida com
`Content-Security-Policy: sandbox` sem `allow-same-origin`, e isso faz o
`sessionStorage` lançar exceção. Não tente contornar: já foi testado na
instância e o n8n ignora um cabeçalho próprio. O código trata a exceção.

**Escapes em nó de Code.** O texto atravessa duas camadas antes de chegar no
n8n, e um `\n` escrito à mão vira quebra de linha de verdade dentro do
JavaScript — erro de sintaxe no workflow. Use `String.fromCharCode`.

---

## O relatório final

Uma página, sem adjetivo:

- o que foi criado, com os identificadores
- o resultado de cada item de A, B, C e D, com o número medido
- o que ficou de fora e por quê
- o que precisa de decisão humana

Se algum item de **A** falhar, pare e avise: significa que o Missner foi
tocado, e isso tem de ser revertido antes de qualquer outra coisa.
