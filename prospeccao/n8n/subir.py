#!/usr/bin/env python3
"""
Sobe a tela de uma marca para a Data Table `prospeccao_ui`.

    export N8N_JWT=...
    python3 subir.py                  # Missner
    python3 subir.py --marca andritex

A tela mora na Data Table, não no arquivo do workflow: assim trocar o HTML
é uma linha de 100 KB numa tabela, e não republicar um workflow. O
workflow `<Marca> · App` só lê a linha do `slug` da marca e devolve.

As marcas dividem a MESMA tabela e se distinguem pelo `slug_ui` — ver
marcas.py. Subir uma não toca na outra, e isto é conferido no fim.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))

from atom import api, tabela            # noqa: E402
from marcas import marca as achar_marca  # noqa: E402
sys.path.insert(0, str(AQUI.parent / "web"))
from montar import montar                # noqa: E402


def subir(nome_marca: str) -> None:
    m = achar_marca(nome_marca)
    slug = m["slug_ui"]
    html = montar(nome_marca)

    t = tabela("prospeccao_ui")
    if not t:
        raise SystemExit("falta a Data Table prospeccao_ui")
    tid = t["id"]

    antes = {l["slug"]: len(l.get("html") or "")
             for l in api(f"/data-tables/{tid}/rows?limit=50").get("data", [])}

    linha = {"slug": slug, "html": html,
             "atualizado_em": datetime.now(timezone.utc)
                              .isoformat(timespec="seconds")}
    api(f"/data-tables/{tid}/rows/upsert", "POST", {
        "filter": {"type": "and",
                   "filters": [{"columnName": "slug", "condition": "eq",
                                "value": slug}]},
        "data": linha, "returnData": True})

    depois = {l["slug"]: len(l.get("html") or "")
              for l in api(f"/data-tables/{tid}/rows?limit=50").get("data", [])}

    print("%s · slug %s · %d KB" % (m["nome"], slug, len(html.encode()) // 1024))
    for s in sorted(set(antes) | set(depois)):
        a, d = antes.get(s), depois.get(s)
        if s == slug:
            marcador = "subiu" if d else "FALHOU"
        else:
            marcador = "intacta" if a == d else "MEXEU — ERRO"
        print("   %-14s %s  %s -> %s bytes" % (s, marcador, a, d))
    if any(antes.get(s) != depois.get(s) for s in antes if s != slug):
        raise SystemExit("a tela de outra marca mudou — isso é erro")


if __name__ == "__main__":
    args = sys.argv[1:]
    qual = "missner"
    if "--marca" in args:
        i = args.index("--marca")
        qual = args[i + 1]
    subir(qual)
