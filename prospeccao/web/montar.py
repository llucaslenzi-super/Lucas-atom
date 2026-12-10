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
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
WORDMARK = "marca.png"

sys.path.insert(0, str(AQUI.parent / "cnpj"))
import colunas as C   # noqa: E402

# O nome de cada bloco na tela. As CHAVES são conferidas contra o
# colunas.py: um bloco novo lá sem nome aqui derruba a montagem, em vez de
# sumir calado da ficha — que é exatamente como uma coluna some sem ninguém
# ver.
TITULO_BLOCO = {
    "nucleo":      "Identificação",
    "entrega":     "Entrega",
    "redes":       "Redes e presença",
    "empresa":     "Cadastro",
    "fiscal":      "Regime fiscal",
    "atividade":   "Atividades secundárias",
    "programas":   "Programas e situação especial",
    "endereco":    "Endereço",
    "socios":      "Sócios",
    "dividas":     "Dívidas",
    "scraping":    "Coleta na internet",
    "procedencia": "Procedência do dado",
}

# Estes dois a ficha abre fechados: dizem de ONDE veio o dado, não o que o
# dado é. Quem abre a ficha quer a empresa primeiro.
RECOLHIDOS = ("scraping", "procedencia")

# Campos que a Receita guarda como AAAAMMDD, mais o carimbo ISO da extração.
# A lista é EXPLÍCITA de propósito: "oito dígitos" também descreve o CNPJ
# Base — medido, 50 de 50 linhas — e uma regra pelo valor transformaria
# 20130304, que é um CNPJ base legítimo, em 04/03/2013 na cara do cliente.
# entregue_antes_em fica de fora: o entregues.py já grava dd/mm/aaaa.
DATAS = ("data_situacao", "data_abertura", "data_simples",
         "data_exclusao_simples", "data_mei", "data_exclusao_mei",
         "socios_entrada", "extraido_em")


def colunas_info() -> str:
    """
    O mapa que a ficha usa, gerado do colunas.py — nunca copiado à mão.
    A lista entregue traz só as colunas que tinham valor, e isso muda de
    lista para lista, então o casamento é pelo RÓTULO, não pela posição.
    """
    faltando = set(C.BLOCOS) - set(TITULO_BLOCO)
    if faltando:
        raise SystemExit("bloco sem nome de tela em montar.py: "
                         + ", ".join(sorted(faltando)))
    sobrando = set(TITULO_BLOCO) - set(C.BLOCOS)
    if sobrando:
        raise SystemExit("nome de bloco que o colunas.py não tem: "
                         + ", ".join(sorted(sobrando)))

    de, multi = {}, {}
    for bloco, campos in C.BLOCOS.items():
        for campo in campos:
            rotulo = C.ROTULOS.get(campo)
            if not rotulo:
                raise SystemExit("campo sem rótulo no colunas.py: " + campo)
            de[rotulo] = bloco
            if campo in C.MULTIVALOR:
                multi[rotulo] = 1

    datas = {}
    for campo in DATAS:
        if campo not in C.ROTULOS:
            raise SystemExit("campo de data que o colunas.py não tem: " + campo)
        datas[C.ROTULOS[campo]] = 1

    return json.dumps({
        "datas": datas,
        "blocos": [[b, TITULO_BLOCO[b], 1 if b in RECOLHIDOS else 0]
                   for b in C.BLOCOS],
        "de": de,
        "multi": multi,
        "sep": C.SEPARADOR["csv"],
    }, ensure_ascii=False, sort_keys=True)


def montar() -> str:
    html = (AQUI / "app.html").read_text(encoding="utf-8")
    css = (AQUI / "estilo.css").read_text(encoding="utf-8")

    for marcador in ("/*{{ESTILO}}*/", "/*{{COLUNAS}}*/"):
        if marcador not in html:
            raise SystemExit("app.html perdeu o marcador " + marcador)

    png = (AQUI / WORDMARK).read_bytes()
    dado = "data:image/png;base64," + base64.b64encode(png).decode()
    css = css.replace(":root {", ":root {\n  --marca: url('%s');" % dado, 1)
    if "--marca:" not in css:
        raise SystemExit("estilo.css perdeu o :root — a marca não entrou")

    html = html.replace("/*{{COLUNAS}}*/", colunas_info())
    return html.replace("/*{{ESTILO}}*/", css)


if __name__ == "__main__":
    saida = montar()
    if sys.argv[1:]:
        Path(sys.argv[1]).write_text(saida, encoding="utf-8")
        print("%d KB · %s" % (len(saida.encode()) // 1024, sys.argv[1]))
    else:
        sys.stdout.write(saida)
