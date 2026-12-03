#!/usr/bin/env python3
"""
As marcas que a mesma ferramenta atende.

Uma instalação, várias marcas. O que muda é esta tabela: nome na tela,
caminho dos webhooks, chave do rascunho no navegador, cores e wordmark.
O resto — as 1.450 linhas do app.html, as 653 do estilo.css, a VM inteira —
é o mesmo arquivo para todas.

Por que o `slug` existe separado do `caminho`: as telas das duas marcas são
servidas pelo MESMO domínio (a instância do n8n), então elas compartilham o
sessionStorage do navegador. Sem chave diferente, entrar numa marca
deixaria a senha e o rascunho da outra à mão.

Dois webhooks são compartilhados pelas marcas, de propósito, e o campo
`comum` é o nome deles: `prospeccao-baixar` e `prospeccao-opcoes`. O
primeiro já era público por desenho — a chave do arquivo É a credencial do
download. O segundo serve 885 KB de municípios e CNAEs do país, dado
público, e compartilhar faz o cache do navegador valer para as duas telas
em vez de duplicar execução. Nenhum dos dois carrega nome de marca na URL:
"prospeccao" é genérico.

A marca `missner` é a original: os valores dela são os que já estavam
escritos no estilo.css e no app.html, então a substituição dela é
identidade — e isso é testado, porque é a prova de que pendurar a segunda
marca não mexeu na primeira.
"""

MARCAS = {
    "missner": {
        "nome": "Missner",
        "slug": "missner",
        "caminho": "prospeccao",
        "comum": "prospeccao",
        # A linha do pedido da original não tem marca gravada: ela é
        # anterior à coluna. Ver ORIGINAL em n8n/publicar.py.
        "prefixo_cliente": "",
        "slug_ui": "app",
        "assinatura": "Um toque de cuidado",
        "wordmark": "marca.png",
        "wordmark_proporcao": 360 / 81,
        # Montserrat é a fonte do site da Missner; Playfair Display itálico
        # é a voz editorial do catálogo dela.
        "fontes": ("Montserrat:wght@400;500;600;700"
                   "&family=Playfair+Display:ital,wght@1,500;1,600"),
        "css_extra": "",
        # Vazio de propósito: a original é o que está no estilo.css.
        "cores": {},
    },
    "andritex": {
        "nome": "ANDRITEX",
        "slug": "andritex",
        "caminho": "andritex",
        "comum": "prospeccao",
        # O registro de "entregou, não volta" da VM é por NOME de cliente.
        # Sem prefixo, um "Fulano" da Andritex e um "Fulano" da Missner
        # seriam o mesmo cliente e roubariam empresas um do outro.
        "prefixo_cliente": "andritex:",
        "slug_ui": "app-andritex",
        "assinatura": "Tradição e Tecnologia na Confecção Têxtil",
        # O wordmark REAL, tirado do logotipo que o cliente mandou. É
        # máscara de alfa, como o da Missner: a cor vem de currentColor, e
        # o cinza do "TEX" virou alfa parcial — então o contraste de duas
        # tintas do logotipo sobrevive em navy sobre claro E em branco
        # sobre navy, com um arquivo só.
        "wordmark": "marca-andritex.png",
        # O wordmark da Missner é 360x81 (4,4:1); este é 315x43 (7,3:1).
        # Sem isto a marca entraria encaixotada na medida da outra.
        "wordmark_proporcao": 315 / 43,
        # CORES MEDIDAS DO LOGOTIPO, pixel a pixel, não escolhidas:
        #   #24304a  a tinta de "ANDRI"
        #   #888e96  a tinta de "TEX"
        #   #4fb0c8  o quadrado do símbolo
        #   #80a8a8  a linha "Tradição e Tecnologia..."
        # O que é derivado, e por quê, está marcado abaixo.
        "cores": {
            "--navy":      "#24304a",   # medido: ANDRI
            "--navy-deep": "#1a2335",   # derivado: ANDRI escurecido
            "--navy-ink":  "#141b29",   # derivado
            # Derivado do ciano do símbolo, escurecido até passar 4,5:1 em
            # texto pequeno sobre branco. O #4fb0c8 do logotipo dá 2,2:1 e
            # não serve para texto — serve para preenchimento, e é onde
            # ele está, em --salmao e --mint.
            "--peri":      "#1f7a93",
            "--mint":      "#a9d8e4",   # derivado: ciano do símbolo, claro
            "--mint-pale": "#e7f4f8",   # derivado
            "--salmao":    "#4fb0c8",   # medido: o quadrado do símbolo
            "--ice":       "#f3f5f8",
            "--ice-deep":  "#e6eaf1",
            "--tinta":     "#182134",
            "--cinza":     "#596277",
            "--borda":     "#e0e5ee",
            "--foco":      "#1f7a93",
            "--sh":        "0 1px 3px rgba(26,35,53,.08)",
            "--sh-lg":     "0 10px 30px rgba(26,35,53,.22)",
        },
        # O logotipo da Andritex é sans técnica, sem nenhum traço
        # editorial. O Playfair itálico da Missner não entra aqui — e nem
        # é baixado: sai da linha de fontes também, o que é uma requisição
        # a menos no carregamento da tela.
        "fontes": "Montserrat:wght@400;500;600;700",
        "css_extra": """
/* ---------- tipografia da marca ---------- */
/* A voz é a do logotipo: Montserrat, reta, sem itálico. */
h1, .assinatura { font-family: var(--ui); font-style: normal; }
h1 { font-weight: 600; letter-spacing: -.02em; }
.assinatura { font-size: 12px; letter-spacing: .04em; }
""",
    },
}


def marca(nome: str) -> dict:
    m = MARCAS.get(str(nome).strip().lower())
    if not m:
        raise SystemExit("marca desconhecida: %s (tem: %s)"
                         % (nome, ", ".join(sorted(MARCAS))))
    return m
