"""
A camada de marca: uma instalação, várias marcas.

O que estes testes guardam é a coisa que, se quebrar, quebra em silêncio e
só aparece na frente do cliente: a tela de uma marca com a cara, a senha ou
os pedidos de outra, ou um texto ilegível porque ninguém mediu o contraste.
"""
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "web"))

import marcas                      # noqa: E402
from montar import PONTOS, montar  # noqa: E402

ORIGINAL = "missner"
TODAS = sorted(marcas.MARCAS)


# ─────────────────────────────── a tabela de marcas

CAMPOS = ("nome", "slug", "caminho", "comum", "prefixo_cliente", "slug_ui",
          "assinatura", "wordmark", "wordmark_proporcao", "cores",
          "fontes", "css_extra")


@pytest.mark.parametrize("nome", TODAS)
def test_marca_tem_todos_os_campos(nome):
    faltam = [c for c in CAMPOS if c not in marcas.MARCAS[nome]]
    assert not faltam, "marca %s sem %s" % (nome, faltam)


def test_nada_se_repete_entre_marcas():
    """Slug, caminho e tela repetidos é uma marca lendo a outra."""
    for campo in ("slug", "caminho", "slug_ui", "prefixo_cliente", "nome"):
        vistos = [marcas.MARCAS[m][campo] for m in TODAS]
        assert len(set(vistos)) == len(vistos), "campo %s repetido: %s" % (campo, vistos)


def test_so_a_original_tem_prefixo_vazio():
    """O prefixo separa o registro de entregues, que é por nome de cliente."""
    for m in TODAS:
        vazio = marcas.MARCAS[m]["prefixo_cliente"] == ""
        assert vazio == (m == ORIGINAL), m


def test_o_arquivo_do_wordmark_existe_e_bate_com_a_proporcao():
    from PIL import Image
    for m in TODAS:
        arq = marcas.MARCAS[m]["wordmark"]
        if not arq:
            continue
        im = Image.open(RAIZ / "web" / arq)
        real = im.size[0] / im.size[1]
        dito = marcas.MARCAS[m]["wordmark_proporcao"]
        assert abs(real - dito) < 0.01, "%s: %s diz %.2f, o arquivo é %.2f" % (
            m, arq, dito, real)
        assert im.mode == "RGBA", "%s: o wordmark é máscara, precisa de alfa" % m


# ─────────────────────────────── a montagem da página

@pytest.mark.parametrize("nome", TODAS)
def test_a_pagina_monta(nome):
    assert len(montar(nome)) > 50_000


def test_os_pontos_de_marca_existem_todos_no_app():
    """
    Se um ponto sumir do app.html, a montagem já falha. Este teste é o
    contrário: garante que a LISTA não envelheceu — que nenhum ponto foi
    removido daqui enquanto continuava no HTML.
    """
    html = (RAIZ / "web" / "app.html").read_text(encoding="utf-8")
    for acha, _troca, quantos in PONTOS:
        assert html.count(acha) == quantos, acha


def test_uma_marca_nao_vaza_na_pagina_da_outra():
    for m in TODAS:
        pagina = montar(m).lower()
        for outra in TODAS:
            if outra == m:
                continue
            assert outra not in pagina, "a página de %s cita %s" % (m, outra)


def test_cada_pagina_fala_com_os_webhooks_dela():
    for m in TODAS:
        cfg = marcas.MARCAS[m]
        pagina = montar(m)
        assert '"/%s-api"' % cfg["caminho"] in pagina
        assert '"/%s-baixar?c="' % cfg["comum"] in pagina
        assert '"/%s-opcoes"' % cfg["comum"] in pagina
        # as telas moram no MESMO domínio: chave de navegador separada
        assert '"%s.rascunho"' % cfg["slug"] in pagina
        assert '"%s.senha"' % cfg["slug"] in pagina


def test_wordmark_de_outra_proporcao_ganha_medida_propria():
    """
    O estilo.css fixa largura E altura do wordmark na proporção da marca
    original. Sem o bloco de medida, uma marca mais larga entra
    encaixotada no meio da caixa da outra, menor do que cabe.
    """
    for m in TODAS:
        cfg = marcas.MARCAS[m]
        if not cfg["wordmark"]:
            continue
        propria = abs(cfg["wordmark_proporcao"]
                      - marcas.MARCAS[ORIGINAL]["wordmark_proporcao"]) > 0.01
        pagina = montar(m)
        tem = "medida do wordmark desta marca" in pagina
        assert tem == propria, m
        if propria:
            alt = round(272 / cfg["wordmark_proporcao"])
            assert ".marca.grande  { width: 272px; height: %dpx; }" % alt in pagina


def test_a_pagina_da_original_nao_muda():
    """
    A prova de que pendurar uma marca nova não mexeu na que está no ar: a
    troca da original é identidade em todos os pontos, então a página sai
    igual à de antes desta camada existir.
    """
    html = montar(ORIGINAL)
    assert "<title>Missner · Agente de Prospecção</title>" in html
    assert "Um toque de cuidado" in html
    assert '"/prospeccao-api"' in html
    assert '"missner.rascunho"' in html
    assert "Playfair+Display" in html
    # a original não ganha bloco de medida nem css extra
    assert "medida do wordmark desta marca" not in html
    assert "tipografia da marca" not in html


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


def _tokens(nome):
    css = (RAIZ / "web" / "estilo.css").read_text(encoding="utf-8")
    raiz = css.split(":root {", 1)[1].split("\n}", 1)[0]
    t = {k: v.strip() for k, v in re.findall(r"(--[a-z-]+):\s*([^;]+);", raiz)}
    t.update(marcas.MARCAS[nome]["cores"])
    return t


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


@pytest.mark.parametrize("nome", TODAS)
def test_contraste(nome):
    t = _tokens(nome)
    ruins = []
    for rotulo, a, b, minimo in PARES:
        r = _razao(t[a], t[b])
        if r < minimo:
            ruins.append("%s: %s sobre %s = %.2f:1 (precisa %.1f)"
                         % (rotulo, t[a], t[b], r, minimo))
    # a barra de cima e os cartões navy: branco cheio e branco a 76%
    for rotulo, alfa in (("branco no navy", 1.0), ("apoio no navy", 0.76)):
        c = _sobre("#ffffff", t["--navy"], alfa)
        r = _razao(c, t["--navy"])
        if r < 4.5:
            ruins.append("%s: %s sobre %s = %.2f:1" % (rotulo, c, t["--navy"], r))
    assert not ruins, "\n".join([nome] + ruins)
