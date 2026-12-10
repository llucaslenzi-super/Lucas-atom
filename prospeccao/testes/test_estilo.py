"""
O estilo e a montagem da página.

O que estes testes guardam é a coisa que quebra em silêncio e só aparece na
frente do cliente: um texto que ninguém mediu e ninguém lê, um wordmark
esmagado, ou uma página que foi publicada sem estilo nenhum.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "web"))

from montar import montar, WORDMARK   # noqa: E402

CSS = (RAIZ / "web" / "estilo.css").read_text(encoding="utf-8")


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
    limpo = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    raiz = limpo.split(":root {", 1)[1].split("\n}", 1)[0]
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
