#!/usr/bin/env python3
"""
Monta a página única de uma marca: estilo.css e o wordmark entram dentro do
app.html, e os pontos da marca são trocados.

O wordmark é máscara, não imagem colorida: a cor sai de currentColor, então
o mesmo arquivo serve navy sobre claro e branco sobre navy. O da Missner é a
marca de verdade, extraída do arquivo dela — não uma fonte parecida.

A marca entra por `--marca <nome>`, da tabela em `marcas.py`. Sem o
parâmetro, sai a Missner, e a saída é IDÊNTICA à de antes desta camada
existir: a troca da marca original é identidade em todos os pontos, e isso
é testado. É a prova de que pendurar uma segunda marca não mexeu na
primeira.
"""
import base64
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from marcas import MARCAS, marca as achar_marca      # noqa: E402

ORIGINAL = "missner"

# Cada ponto da página que carrega a marca. A contagem esperada vai junto:
# se o app.html mudar e um ponto sumir (ou aparecer de novo), a montagem
# falha em vez de publicar uma tela meio trocada.
PONTOS = [
    ("<title>Missner · Agente de Prospecção</title>",
     "<title>{nome} · Agente de Prospecção</title>", 1),
    # Chave do rascunho e da senha no navegador. As duas telas moram no
    # MESMO domínio do n8n, então sem prefixo diferente uma lê a outra.
    ('"missner.', '"{slug}.', 5),
    ('"/prospeccao-api"',       '"/{caminho}-api"',       1),
    # Estes dois são compartilhados pelas marcas: ver `comum` em marcas.py.
    ('"/prospeccao-baixar?c="', '"/{comum}-baixar?c="', 1),
    ('"/prospeccao-opcoes"',    '"/{comum}-opcoes"',    1),
    (">Um toque de cuidado<", ">{assinatura}<", 1),
    ("family=Montserrat:wght@400;500;600;700"
     "&family=Playfair+Display:ital,wght@1,500;1,600",
     "family={fontes}", 1),
]

# Sem arquivo de marca, o wordmark sai em tipo: a máscara é desligada e a
# palavra entra por ::after, para não precisar mexer no app.html.
CSS_TIPO = """
/* ---------- wordmark em tipo ---------- */
/* Esta marca não tem arquivo: até o PNG chegar, o nome sai composto.
   A máscara é desligada aqui, e não removida do bloco acima, para que
   trocar de volta seja apagar este bloco. */
.marca {
  width: auto; height: auto;
  background-color: transparent;
  -webkit-mask: none; mask: none;
  font-weight: 700;
  letter-spacing: .16em;
  line-height: 1;
  white-space: nowrap;
}
.marca::after { content: "%s"; font-size: 24px; }
.marca.grande::after { font-size: 38px; }
.marca.pequena::after { font-size: 17px; }
"""


MEDIDA = """
/* ---------- medida do wordmark desta marca ---------- */
.marca         { width: %dpx; height: %dpx; }
.marca.grande  { width: %dpx; height: %dpx; }
.marca.pequena { width: %dpx; height: %dpx; }
"""


def montar(nome_marca: str = "missner") -> str:
    m = achar_marca(nome_marca)
    html = (AQUI / "app.html").read_text(encoding="utf-8")
    css = (AQUI / "estilo.css").read_text(encoding="utf-8")

    if "/*{{ESTILO}}*/" not in html:
        raise SystemExit("app.html perdeu o marcador /*{{ESTILO}}*/")

    # 1. as cores da marca, dentro do :root e só dentro dele
    if m["cores"]:
        # O comentário de abertura do estilo.css documenta de onde saiu a
        # paleta da Missner, medida do catálogo dela. Numa página de outra
        # marca ele é falso, então é trocado — não é só enfeite: é a
        # procedência das cores, e ela muda com a marca.
        fim = css.index("*/") + 2
        css = ("/* %s · Agente de Prospecção\n"
               "   Cores em `prospeccao/web/marcas.py`. */" % m["nome"]) + css[fim:]
        abre = css.index(":root {")
        fecha = css.index("\n}", abre)
        raiz, resto = css[abre:fecha], css[fecha:]
        for token, valor in m["cores"].items():
            novo, n = re.subn(r"(%s:\s*)[^;]+;" % re.escape(token),
                              lambda g: g.group(1) + valor + ";", raiz, count=1)
            if n != 1:
                raise SystemExit("estilo.css não tem o token %s no :root" % token)
            raiz = novo
        css = css[:abre] + raiz + resto

    # 2. o wordmark: arquivo em máscara, ou o nome em tipo
    if nome_marca.strip().lower() != ORIGINAL:
        # O comentário do bloco .marca nomeia a marca original. Na página
        # de outra marca ele é falso. Trocado aqui, e não no estilo.css,
        # porque mexer no estilo.css mudaria a página da original — e ela
        # não muda.
        alvo = "O wordmark é o arquivo real da Missner, em máscara"
        if alvo not in css:
            raise SystemExit("estilo.css mudou: o comentário do .marca sumiu")
        css = css.replace(alvo, "O wordmark da marca é arquivo em máscara")
    if m["wordmark"]:
        png = (AQUI / m["wordmark"]).read_bytes()
        dado = "data:image/png;base64," + base64.b64encode(png).decode()
        css = css.replace(":root {", ":root {\n  --marca: url('%s');" % dado, 1)
        if "--marca:" not in css:
            raise SystemExit("estilo.css perdeu o :root — a marca não entrou")
        # O estilo.css fixa largura E altura do wordmark, na proporção da
        # marca original. Uma marca mais larga entraria encaixotada no
        # meio da caixa da outra, menor do que cabe. A largura manda, e a
        # altura sai da proporção real do arquivo.
        prop = m["wordmark_proporcao"]
        if abs(prop - MARCAS[ORIGINAL]["wordmark_proporcao"]) > 0.01:
            css += MEDIDA % tuple(
                v for lrg in (190, 272, 132)
                for v in (lrg, round(lrg / prop)))
    else:
        if '"' in m["nome"]:
            raise SystemExit("nome de marca com aspas quebra o content do CSS")
        css += CSS_TIPO % m["nome"]

    css += m["css_extra"]
    html = html.replace("/*{{ESTILO}}*/", css)

    # 3. os pontos da marca no HTML
    for acha, troca, quantos in PONTOS:
        n = html.count(acha)
        if n != quantos:
            raise SystemExit("app.html tem %d de %r, esperado %d"
                             % (n, acha, quantos))
        html = html.replace(acha, troca.format(**m))
    return html


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    qual = "missner"
    if "--marca" in args:
        i = args.index("--marca")
        qual = args[i + 1]
        del args[i:i + 2]
    saida = montar(qual)
    if args:
        Path(args[0]).write_text(saida, encoding="utf-8")
        print("%s · %d KB · %s" % (qual, len(saida.encode()) // 1024, args[0]))
    else:
        sys.stdout.write(saida)
