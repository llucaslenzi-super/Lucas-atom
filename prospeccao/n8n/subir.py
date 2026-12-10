#!/usr/bin/env python3
"""
Sobe a tela para a Data Table `prospeccao_ui`.

    export N8N_JWT=...
    python3 subir.py

A tela mora na Data Table, não no arquivo do workflow: assim trocar o HTML
é uma linha de 100 KB numa tabela, e não republicar um workflow. O workflow
`Prospecção · App` só lê a linha do slug e devolve.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "web"))

from atom import api, tabela   # noqa: E402
from montar import montar      # noqa: E402

SLUG = "app"


def subir() -> None:
    html = montar()

    t = tabela("prospeccao_ui")
    if not t:
        raise SystemExit("falta a Data Table prospeccao_ui")
    tid = t["id"]

    antes = {l["slug"]: len(l.get("html") or "")
             for l in api(f"/data-tables/{tid}/rows?limit=50").get("data", [])}

    linha = {"slug": SLUG, "html": html,
             "atualizado_em": datetime.now(timezone.utc)
                              .isoformat(timespec="seconds")}
    api(f"/data-tables/{tid}/rows/upsert", "POST", {
        "filter": {"type": "and",
                   "filters": [{"columnName": "slug", "condition": "eq",
                                "value": SLUG}]},
        "data": linha, "returnData": True})

    depois = {l["slug"]: len(l.get("html") or "")
              for l in api(f"/data-tables/{tid}/rows?limit=50").get("data", [])}

    print("slug %s · %d KB" % (SLUG, len(html.encode()) // 1024))
    for s in sorted(set(antes) | set(depois)):
        a, d = antes.get(s), depois.get(s)
        marcador = ("subiu" if d else "FALHOU") if s == SLUG else "intacta"
        print("   %-14s %s  %s -> %s" % (s, marcador, a, d))
    # A tabela é só da prospecção, mas ela é compartilhada com qualquer linha
    # que alguém ponha ali: mexer em linha que não é a nossa é erro.
    estranhas = [s for s in antes if s != SLUG and antes.get(s) != depois.get(s)]
    if estranhas:
        raise SystemExit("mexi em linha que não era minha: %s" % estranhas)


if __name__ == "__main__":
    subir()
