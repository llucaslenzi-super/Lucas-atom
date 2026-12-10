"""
O estilo e a montagem da página.

O que estes testes guardam é a coisa que quebra em silêncio e só aparece na
frente do cliente: um texto que ninguém mediu e ninguém lê, um wordmark
esmagado, ou uma página que foi publicada sem estilo nenhum.
"""
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "web"))

from montar import montar, WORDMARK   # noqa: E402

CSS = (RAIZ / "web" / "estilo.css").read_text(encoding="utf-8")

# Os comentários saem ANTES de qualquer busca no CSS. Eles registram o
# que foi medido e o que saiu — e um comentário que cite a coisa que o
# teste proíbe (ou um token) faz o teste mentir nos dois sentidos.
CSS_LIMPO = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)


# ─────────────────────────────── a montagem

def test_a_pagina_monta():
    html = montar()
    assert len(html) > 50_000
    # os dois placeholders têm que ter sido preenchidos
    assert "/*{{ESTILO}}*/" not in html
    assert "--marca: url('data:image/png;base64," in html


def test_a_pagina_leva_o_estilo_inteiro():
    """Publicar sem estilo dá uma tela branca de texto cru, e dá para não ver."""
    html = montar()
    assert ".painel-corpo" in html and ".barra-topo" in html


def test_a_pagina_fala_com_os_webhooks_certos():
    html = montar()
    for caminho in ('"/prospeccao-api"', '"/prospeccao-baixar?c="',
                    '"/prospeccao-opcoes"'):
        assert caminho in html, caminho


# ─────────────────────────────── o wordmark

def test_o_wordmark_existe_e_e_mascara():
    from PIL import Image
    im = Image.open(RAIZ / "web" / WORDMARK)
    assert im.mode == "RGBA", "o wordmark é máscara, precisa de alfa"


def test_o_wordmark_nao_entra_esmagado():
    """
    O estilo fixa largura E altura. Se o arquivo mudar de proporção e a
    medida não, a marca entra espremida — e ninguém olha o CSS por isso.
    """
    from PIL import Image
    im = Image.open(RAIZ / "web" / WORDMARK)
    real = im.size[0] / im.size[1]
    for classe in (r"\.marca", r"\.marca\.grande", r"\.marca\.pequena"):
        m = re.search(classe + r"\s*{[^}]*?width:\s*(\d+)px;\s*height:\s*(\d+)px", CSS)
        assert m, "o estilo não fixa a medida de %s" % classe
        dito = int(m.group(1)) / int(m.group(2))
        assert abs(real - dito) < 0.06, (
            "%s diz %.2f, o arquivo é %.2f" % (classe, dito, real))


# ─────────────────────────────── contraste, medido

PARES = [   # (rótulo, token do texto, token do fundo, mínimo WCAG)
    ("texto no corpo",          "--tinta",     "--ice",        4.5),
    ("texto na superfície",     "--tinta",     "--superficie", 4.5),
    ("apoio na superfície",     "--cinza",     "--superficie", 4.5),
    ("apoio no corpo",          "--cinza",     "--ice",        4.5),
    ("apoio no recuo",          "--cinza",     "--ice-deep",   4.5),
    ("acento na superfície",    "--peri",      "--superficie", 4.5),
    ("título sobre o corpo",    "--navy",      "--ice",        4.5),
    ("pílula de marca",         "--navy-deep", "--mint",       4.5),
    ("aviso informativo",       "--navy-deep", "--mint-pale",  4.5),
    ("positivo",                "--ok",        "--ok-bg",      4.5),
    ("atenção",                 "--atencao",   "--atencao-bg", 4.5),
    ("erro",                    "--erro",      "--erro-bg",    4.5),
    ("anel de foco",            "--foco",      "--ice",        3.0),
]


def _tokens():
    # Os comentários saem ANTES de procurar token: um comentário que cite
    # um token (e eles citam, é onde a medida fica registrada) engole o
    # token seguinte, e o teste some sem falhar.
    raiz = CSS_LIMPO.split(":root {", 1)[1].split("\n}", 1)[0]
    return {k: v.strip() for k, v in re.findall(r"(--[a-z-]+):\s*([^;]+);", raiz)}


def _luz(cor):
    cor = cor.lstrip("#")
    canais = [int(cor[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    canais = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
              for c in canais]
    return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]


def _razao(a, b):
    la, lb = sorted((_luz(a), _luz(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _sobre(cor, fundo, alfa):
    f = [int(fundo.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    c = [int(cor.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(
        round(c[i] * alfa + f[i] * (1 - alfa)) for i in range(3))


def test_contraste():
    t = _tokens()
    ruins = []
    for rotulo, a, b, minimo in PARES:
        r = _razao(t[a], t[b])
        if r < minimo:
            ruins.append("%s: %s sobre %s = %.2f:1 (precisa %.1f)"
                         % (rotulo, t[a], t[b], r, minimo))
    # a tela de entrar e o que for navy: branco cheio e branco a 76%
    for rotulo, alfa in (("branco no navy", 1.0), ("apoio no navy", 0.76)):
        c = _sobre("#ffffff", t["--navy"], alfa)
        r = _razao(c, t["--navy"])
        if r < 4.5:
            ruins.append("%s: %s sobre %s = %.2f:1" % (rotulo, c, t["--navy"], r))
    assert not ruins, "\n".join(ruins)


# ─────────────────────────────── o fluxo de dois passos

HTML = (RAIZ / "web" / "app.html").read_text(encoding="utf-8")


def _bloco_p2():
    """O miolo do passo 2 — o que o cliente vê antes de clicar em entregar."""
    dentro = HTML.split('<div id="p2" hidden>', 1)[1]
    # o bloco dos botões é irmão do #p2, não filho: para aí.
    return dentro.split("<!-- Voltar empurra", 1)[0]


def test_o_fluxo_tem_dois_passos():
    """Origem → Critérios → entrega. O passo 3 saiu e não volta sozinho."""
    passos = HTML.split('id="passos"', 1)[1].split("<!-- passo 1 -->", 1)[0]
    assert passos.count('class="passo') == 2
    assert 'data-p="3"' not in HTML
    assert 'id="p3"' not in HTML
    assert "[1, 2].forEach" in HTML


def test_a_conferencia_fica_no_rodape_do_passo_2():
    """
    Tirar a TELA foi o pedido; tirar a conferência seria outra coisa. Criar
    um pedido gasta dinheiro e queima empresas do cliente para sempre, então
    o resumo e o aviso têm que estar na frente dele na hora do clique.
    """
    p2 = _bloco_p2()
    assert 'class="confirmacao"' in p2
    assert 'id="resumo"' in p2
    assert "Isto não volta atrás." in p2


def test_o_resumo_nao_fala_mais_de_listas_de_100():
    """A linha que o Lucas riscou no print. O número de listas é ruído."""
    assert "Listas de 100" not in HTML


def test_o_botao_de_entregar_so_acende_com_formulario_valido():
    """
    Antes dava para clicar com o formulário vazio e tomar um erro. Agora o
    botão que gasta dinheiro só acende quando há o que entregar — e quem
    manda nisso é uma função só, chamada de um lugar só.
    """
    assert "function oQueFalta()" in HTML
    assert "b.disabled = !!falta" in HTML
    # guardar() é o funil por onde passa toda mudança de formulário
    guardar = HTML.split("function guardar()", 1)[1].split("\n  }", 1)[0]
    assert "atualizaConfirmacao()" in guardar


def test_nada_de_serifa_italica():
    """O pedido foi 'tudo em sans'. Playfair era a serifada em itálico."""
    fontes = [l for l in HTML.splitlines() if "fonts.googleapis.com/css2" in l]
    assert len(fontes) == 1
    assert "Playfair" not in fontes[0]
    assert "Playfair" not in CSS_LIMPO
    assert "--display" not in CSS_LIMPO


# ─────────────────────────────── os cartões de "Minhas listas"

def test_os_downloads_nao_competem_com_o_botao():
    """
    Um pedido de 370 empresas vira 4 fatias; cada fatia tinha quatro botões
    do mesmo tamanho. Dezesseis botões iguais num cartão — a tela que o
    cliente dele via. Dentro do cartão o download é texto; os botões só
    sobrevivem no rodapé do painel, onde a pessoa já foi buscar o arquivo.
    """
    corpo = HTML.split("function corpoDoCartao", 1)[1].split("\n  }", 1)[0]
    assert "class='baixa'" in corpo
    assert "links.join(" in corpo
    # o `baixar` (botões-fantasma) só pode sair daqui pelo data-baixar
    for pedaco in re.findall(r"h \+= [^;]+;", corpo):
        if "baixar" in pedaco:
            assert "data-baixar" in pedaco, pedaco
    assert ".baixa" in CSS_LIMPO and ".fatia" in CSS_LIMPO


def test_a_barra_de_progresso_esta_no_css_uma_vez_so():
    """Ela estava declarada duas vezes, idêntica. Editar uma não fazia nada."""
    assert len(re.findall(r"(?m)^\.barra \{", CSS_LIMPO)) == 1


def test_o_css_nao_tem_classe_que_ninguem_usa():
    """
    O painel de tela cheia aposentou a lista dentro do cartão e deixou 58
    linhas de CSS que não pintavam nada — e ninguém via, porque CSS morto
    não dá erro. Como o JS mora dentro do app.html, toda classe aplicada em
    tempo de execução também aparece lá: dá para cobrar isso de verdade.
    """
    seletores = " ".join(re.findall(r"(?m)^([^{}]*)\{", CSS_LIMPO))
    classes = sorted(set(re.findall(r"\.([a-z][a-z0-9-]*)", seletores)))
    assert len(classes) > 60, "o extrator de classes parou de achar o CSS"
    orfas = [c for c in classes if c not in HTML]
    assert not orfas, "classe no CSS que o app.html não usa: " + ", ".join(orfas)


# ─────────────────────────────── a ficha da empresa

sys.path.insert(0, str(RAIZ / "cnpj"))
import colunas as COL      # noqa: E402
from montar import colunas_info, DATAS, TITULO_BLOCO   # noqa: E402

INFO = json.loads(colunas_info())


def _sem_comentario(js: str) -> str:
    """
    Comentário é prosa, e prosa colide com código. Já aconteceu três vezes
    aqui: um comentário com "--ice-deep:" engoliu um token, um que citava
    "Playfair" derrubou o teste que proíbe Playfair, e um que dizia
    "QUALQUER" reprovou o teste que proíbe "QUER". Procura-se no código.
    """
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return re.sub(r"(?m)//.*$", "", js)


def _monta() -> str:
    """O código do nó que decide o que a tela recebe. Publicar não acontece."""
    os.environ.setdefault("N8N_JWT", "teste")
    os.environ.setdefault("APP_SENHA", "teste")
    os.environ.setdefault("PONTE_TOKEN", "teste")
    sys.path.insert(0, str(RAIZ / "n8n"))
    import publicar                                     # noqa: E402
    return [n for n in publicar.apiwf["nodes"]
            if n["name"] == "Monta"][0]["parameters"]["jsCode"]


def test_o_servidor_manda_a_lista_inteira():
    """
    O corte morava no nó Monta, não na tela: o botão "mostrar todas as
    colunas" mostrava treze de setenta, porque as outras nunca saíam do
    servidor. Quem corta de novo tem que ser pego aqui.
    """
    js = _sem_comentario(_monta())
    assert "cab.forEach" in js, "o Monta deixou de montar do cabeçalho do CSV"
    assert "QUER" not in js, "voltou a lista branca de colunas no servidor"
    # O invariante de verdade, que nenhum nome de variável captura: a coluna
    # entra se — e só se — tiver nome. Qualquer outra condição ali é um
    # corte, com ou sem lista branca.
    porta = re.search(r"if \(([^)]*)\) idx\.push", js)
    assert porta, "o push de coluna mudou de forma"
    assert porta.group(1).strip() == "n", \
        "o servidor voltou a filtrar coluna: if (" + porta.group(1) + ")"


def test_a_aba_entregues_tem_o_ramo_que_responde():
    """
    Ela nunca funcionou. A tela sempre pediu r.achados e o nó Monta nunca
    teve o ramo: devolvia o payload de pedidos, e a tela lia "ainda não foi
    entregue a nenhum cliente" para QUALQUER cnpj — inclusive para um que
    tinha acabado de sair numa lista. Um ano de respostas erradas numa
    pergunta que existe para evitar entregar a mesma empresa duas vezes.
    """
    js = _sem_comentario(_monta())
    assert "r.acao === 'entregues'" in js
    ramo = js.split("r.acao === 'entregues'", 1)[1].split("if (r.acao", 1)[0]
    assert "limpa('Lê entregues')" in ramo, "o ramo não lê o nó que busca"
    assert "achados" in ramo
    # e a tela continua pedindo exatamente isso
    assert 'chamar("entregues"' in HTML and "r.achados" in HTML


def test_o_mapa_da_ficha_sai_do_colunas_py():
    """
    COLUNAS_INFO é GERADO do exportador, nunca copiado: coluna nova na
    planilha aparece na ficha sozinha. Se alguém transformar isso numa
    lista à mão, ela some da tela sem ninguém ver.
    """
    assert set(INFO["de"]) == set(COL.ROTULOS.values())
    assert set(INFO["multi"]) == {COL.ROTULOS[c] for c in COL.MULTIVALOR}
    assert [b[0] for b in INFO["blocos"]] == list(COL.BLOCOS)
    assert INFO["sep"] == COL.SEPARADOR["csv"]


def test_todo_bloco_do_exportador_tem_nome_de_tela():
    """Bloco novo no colunas.py sem nome aqui sumiria calado da ficha."""
    assert set(TITULO_BLOCO) == set(COL.BLOCOS)


def test_data_e_declarada_por_coluna_e_nao_adivinhada_pelo_valor():
    """
    A armadilha medida: 'oito dígitos' também descreve o CNPJ Base — 50 de
    50 linhas de uma lista real. Uma regra pelo valor transformaria o CNPJ
    base 20130304 em 04/03/2013 na cara do cliente.
    """
    for campo in DATAS:
        assert campo in COL.ROTULOS, campo
    assert set(INFO["datas"]) == {COL.ROTULOS[c] for c in DATAS}
    assert COL.ROTULOS["cnpj_base"] not in INFO["datas"]
    assert COL.ROTULOS["cnpj"] not in INFO["datas"]


def test_a_ficha_fica_fora_do_pedaco_que_se_refaz():
    """
    #corpo-listas é reconstruído inteiro a cada 10 s pela atualização
    automática. A ficha ali dentro fecharia sozinha na mão de quem lê — foi
    exatamente esse o defeito antigo do painel.
    """
    depois = HTML.split('<div id="corpo-listas">', 1)[1]
    fecha = depois.split("</main>", 1)[0]
    assert 'id="ficha"' not in fecha
    assert 'id="ficha"' in HTML


def test_escape_fecha_uma_camada_por_vez():
    """Quem abriu a ficha e aperta Escape quer voltar à lista, não perdê-la."""
    bloco = HTML.split('if (ev.key !== "Escape") return;', 1)[1].split("});", 1)[0]
    # Cada camada é CONSULTADA antes de ser fechada. Conferir só a ordem das
    # chamadas deixava passar um `if (false) return fechaFicha()` — a
    # auditoria pegou isto, o teste não.
    assert re.search(r'E\("ficha"\)\.hidden[^;]*fechaFicha\(\)', bloco)
    assert re.search(r'E\("painel"\)\.hidden[^;]*fechaPainel\(\)', bloco)
    assert bloco.index('E("ficha")') < bloco.index('E("painel")')
    # e fechar o painel leva a ficha junto, senão ela fica órfã na tela
    fechar = HTML.split("function fechaPainel()", 1)[1].split("\n  }", 1)[0]
    assert "fechaFicha()" in fechar
