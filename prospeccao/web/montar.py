#!/usr/bin/env python3
"""
Monta a página única: estilo.css e o wordmark entram dentro do app.html.

O wordmark é máscara, não imagem colorida: a cor sai de currentColor, então
o mesmo arquivo serve navy sobre claro e branco sobre navy. É a marca de
verdade da Missner, extraída do arquivo dela — não uma fonte parecida.

A página servida ao cliente é a SAÍDA deste script, nunca o app.html cru:
aberto direto, ele vem sem estilo e sem wordmark, porque os dois são
placeholders preenchidos aqui.
"""
import base64
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
WORDMARK = "marca.png"


def montar() -> str:
    html = (AQUI / "app.html").read_text(encoding="utf-8")
    css = (AQUI / "estilo.css").read_text(encoding="utf-8")

    if "/*{{ESTILO}}*/" not in html:
        raise SystemExit("app.html perdeu o marcador /*{{ESTILO}}*/")

    png = (AQUI / WORDMARK).read_bytes()
    dado = "data:image/png;base64," + base64.b64encode(png).decode()
    css = css.replace(":root {", ":root {\n  --marca: url('%s');" % dado, 1)
    if "--marca:" not in css:
        raise SystemExit("estilo.css perdeu o :root — a marca não entrou")

    return html.replace("/*{{ESTILO}}*/", css)


if __name__ == "__main__":
    saida = montar()
    if sys.argv[1:]:
        Path(sys.argv[1]).write_text(saida, encoding="utf-8")
        print("%d KB · %s" % (len(saida.encode()) // 1024, sys.argv[1]))
    else:
        sys.stdout.write(saida)
