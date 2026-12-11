#!/usr/bin/env python3
"""Fluxo de pagamento de consultoria credenciada Sebrae/SC.

Pasta base (padrão ~/Sebrae, ou variável SEBRAE_PASTA):

  ~/Sebrae/
    config.json                      URLs do SE Suite/Salesforce e logo
    _modelo/logo.png                 logo usado no cabeçalho do relatório
    <Contrato>/                      uma pasta por carta contrato
      contrato.json                  dados fixos: contratação, empresa, cliente, parcelas
      Parcela 01 - venc 12-08-2026/
        atividades.json              o que foi feito no período (o agente preenche, tu revisa)
        status.json                  em que etapa está
        1-relatorio/                 .docx gerado
        2-assinado/                  tu solta o PDF assinado (ZapSign)
        3-foco/                      relatório de interação (o robô baixa do FOCO/Salesforce)
        4-nf/                        tu solta a NF depois da aprovação

Comandos:
  preparar <pasta do contrato>       cria as pastas das parcelas
  relatorio <pasta da parcela>       gera o .docx a partir do atividades.json
  status                             mostra todas as parcelas e o próximo passo
  marcar <pasta da parcela> <evento> registra salesforce|enviado|aprovado|nf_inserida|pago
  robo <pasta da parcela>            abre o navegador, espera login + ▶ e executa a etapa
  gravar <se_suite|salesforce>       abre o gravador pra mapear os cliques
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = Path(os.environ.get("SEBRAE_PASTA", Path.home() / "Sebrae")).expanduser()
SUBPASTAS = ("1-relatorio", "2-assinado", "3-foco", "4-nf")
EVENTOS = ("salesforce", "enviado", "aprovado", "nf_inserida", "pago")
PRAZO_DOCS_DIAS = 10  # carta contrato: NF + docs em até 10 dias corridos do término


def ler(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def gravar_json(p: Path, dados: dict):
    p.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def config() -> dict:
    p = BASE / "config.json"
    if not p.exists():
        BASE.mkdir(parents=True, exist_ok=True)
        gravar_json(p, {"urls": {"se_suite": "", "salesforce": ""}, "logo": "_modelo/logo.png"})
    return ler(p)


def logo() -> Path:
    """Logo do cabeçalho. Se não existir, tira do primeiro .docx deixado em _modelo/."""
    alvo = BASE / config().get("logo", "_modelo/logo.png")
    if alvo.exists():
        return alvo
    from docx import Document

    for modelo in sorted((BASE / "_modelo").glob("*.docx")):
        for parte in Document(modelo).part.related_parts.values():
            if parte.content_type.startswith("image/"):
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_bytes(parte.blob)
                print(f"✓ logo extraído de {modelo.name}")
                return alvo
    return alvo


def dia(txt: str) -> date:
    return datetime.strptime(txt, "%d/%m/%Y").date()


def nome_parcela(parc: dict) -> str:
    return f"Parcela {int(parc['numero']):02d} - venc {parc['vencimento'].replace('/', '-')}"


def arquivos(pasta: Path, exts: tuple[str, ...] = ()) -> list[Path]:
    if not pasta.is_dir():
        return []
    return sorted(
        f for f in pasta.iterdir()
        if f.is_file() and not f.name.startswith((".", "~$")) and (not exts or f.suffix.lower() in exts)
    )


def contrato_da_parcela(pasta: Path) -> tuple[dict, dict]:
    contrato = ler(pasta.parent / "contrato.json")
    num = int(pasta.name.split()[1])
    parcela = next(p for p in contrato["parcelas"] if int(p["numero"]) == num)
    return contrato, parcela


# ---------------------------------------------------------------- preparar

def cmd_preparar(args):
    pasta = Path(args.pasta).expanduser().resolve()
    contrato = ler(pasta / "contrato.json")
    for parc in contrato["parcelas"]:
        dp = pasta / nome_parcela(parc)
        for s in SUBPASTAS:
            (dp / s).mkdir(parents=True, exist_ok=True)
        if not (dp / "atividades.json").exists():
            gravar_json(dp / "atividades.json", {
                "numero_relatorio": parc["numero"],
                "periodo_inicio": parc.get("periodo_inicio", ""),
                "periodo_fim": parc.get("periodo_fim", ""),
                "data": "",
                "horas_previstas": parc.get("horas"),
                "horas_a_executar": 0,
                "introducao": "",
                "atividades": [],
                "outras_demandas": "",
            })
        if not (dp / "status.json").exists():
            gravar_json(dp / "status.json", {})
        print(f"✓ {dp.name}")


# --------------------------------------------------------------- relatorio

def cmd_relatorio(args):
    from relatorio import ErroRelatorio, gerar, validar

    pasta = Path(args.pasta).expanduser().resolve()
    contrato, _ = contrato_da_parcela(pasta)
    ativ = ler(pasta / "atividades.json")
    try:
        avisos = validar(contrato, ativ)
    except ErroRelatorio as e:
        sys.exit(f"✗ Não gerei o relatório:\n{e}")
    for a in avisos:
        print(f"⚠ {a}")
    empresa = "_".join(contrato["cliente"]["empresa"].replace("Ltda", "").split())
    nome = f"Relatorio_Consultoria_{empresa}_SEBRAE_{int(ativ['numero_relatorio']):02d}.docx"
    docx = gerar(contrato, ativ, pasta / "1-relatorio" / nome, logo())
    print(f"✓ {docx}")
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if args.pdf and soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(docx.parent), str(docx)],
                       check=True, capture_output=True)
        print(f"✓ {docx.with_suffix('.pdf')}")
    elif args.pdf:
        print("⚠ LibreOffice não encontrado: ficou só o .docx (o ZapSign aceita .docx).")


# ------------------------------------------------------------------ status

def etapa(pasta: Path) -> tuple[str, str]:
    st = ler(pasta / "status.json") if (pasta / "status.json").exists() else {}
    if st.get("pago"):
        return "pago", "—"
    if not arquivos(pasta / "1-relatorio", (".docx", ".pdf")):
        return "relatorio", "gerar relatório (agente preenche atividades.json → `relatorio`)"
    if not arquivos(pasta / "2-assinado", (".pdf",)):
        return "assinatura", "assinar no ZapSign e soltar o PDF em 2-assinado/"
    if not st.get("enviado"):
        return "envio", "rodar `robo` (FOCO no Salesforce + SE Suite)"
    if not st.get("aprovado"):
        return "aprovacao", "aguardando aprovação do Sebrae"
    if not arquivos(pasta / "4-nf", (".pdf", ".xml")):
        return "nf", "emitir a NF e soltar em 4-nf/"
    if not st.get("nf_inserida"):
        return "insere_nf", "rodar `robo` (inserir NF)"
    return "pagamento", "aguardando pagamento (até 30 dias da aprovação)"


def cmd_status(_args):
    hoje = date.today()
    linhas = []
    for cj in sorted(BASE.glob("*/contrato.json")):
        contrato = ler(cj)
        for parc in contrato["parcelas"]:
            dp = cj.parent / nome_parcela(parc)
            if not dp.is_dir():
                linhas.append((cj.parent.name, parc, "—", "rodar `preparar` nesse contrato", ""))
                continue
            cod, prox = etapa(dp)
            alerta = ""
            limite = dia(parc["vencimento"]) + timedelta(days=PRAZO_DOCS_DIAS)
            if cod in ("relatorio", "assinatura", "envio") and hoje > limite:
                alerta = f"ATRASADO (limite {limite:%d/%m})"
            elif cod in ("nf", "insere_nf") and hoje.day >= 26:
                alerta = "sistema de NF fechado até dia 1"
            linhas.append((cj.parent.name, parc, cod, prox, alerta))
    if not linhas:
        print(f"Nenhum contrato em {BASE} (cada contrato é uma pasta com contrato.json).")
        return
    for contrato, parc, cod, prox, alerta in linhas:
        print(f"{contrato[:28]:28}  P{int(parc['numero']):02d}  venc {parc['vencimento']}  "
              f"{cod:11}  {prox}" + (f"  ⚠ {alerta}" if alerta else ""))


def cmd_marcar(args):
    pasta = Path(args.pasta).expanduser().resolve()
    st = ler(pasta / "status.json") if (pasta / "status.json").exists() else {}
    st[args.evento] = args.data or date.today().strftime("%d/%m/%Y")
    gravar_json(pasta / "status.json", st)
    print(f"✓ {pasta.name}: {args.evento} = {st[args.evento]}")


# -------------------------------------------------------------------- robo

def cmd_robo(args):
    import robo as r

    pasta = Path(args.pasta).expanduser().resolve()
    contrato, parcela = contrato_da_parcela(pasta)
    cod, prox = etapa(pasta)
    if cod not in ("envio", "insere_nf"):
        sys.exit(f"Nada pro robô agora. Etapa: {cod} → {prox}")

    urls = config()["urls"]
    hoje = date.today().strftime("%d/%m/%Y")
    with r.Robo(urls) as robo:
        sf = robo.aba("salesforce") if cod == "envio" else None
        se = robo.aba("se_suite")
        robo.esperar_play("Faz login no SE Suite" + (" e no Salesforce" if sf else "") +
                          ". Quando estiver tudo logado, aperta o play.", "Play")
        try:
            if cod == "envio":
                st = ler(pasta / "status.json")
                if not st.get("salesforce"):
                    r.foco_registrar_interacao(sf, contrato, parcela, pasta / "3-foco")
                    robo.esperar_play("Confere a interação registrada no FOCO. Tá certo?", "Confirmar")
                    cmd_marcar(argparse.Namespace(pasta=str(pasta), evento="salesforce", data=hoje))
                foco = arquivos(pasta / "3-foco")
                if not foco:
                    sys.exit("✗ Falta o relatório de interação (FOCO) em 3-foco/.")
                anexos = arquivos(pasta / "2-assinado", (".pdf",)) + foco
                r.sesuite_enviar_relatorio(se, contrato, parcela, anexos)
                robo.esperar_play("Confere o processo no SE Suite antes de enviar.", "Enviar")
                cmd_marcar(argparse.Namespace(pasta=str(pasta), evento="enviado", data=hoje))
            else:
                nf = arquivos(pasta / "4-nf", (".pdf", ".xml"))[0]
                r.sesuite_inserir_nf(se, contrato, parcela, nf)
                robo.esperar_play("Confere a NF anexada antes de devolver.", "Devolver")
                cmd_marcar(argparse.Namespace(pasta=str(pasta), evento="nf_inserida", data=hoje))
        except r.NaoMapeado as e:
            print(f"\n✋ Etapa ainda não mapeada: {e}.\n"
                  f"   Roda `python sebrae.py gravar se_suite` (ou salesforce), faz o caminho "
                  f"uma vez e me manda o código gravado.")


def cmd_gravar(args):
    import robo as r

    r.gravar(config()["urls"], args.sistema)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preparar").add_argument("pasta")
    p = sub.add_parser("relatorio")
    p.add_argument("pasta")
    p.add_argument("--pdf", action="store_true", help="também gera PDF (precisa do LibreOffice)")
    sub.add_parser("status")
    p = sub.add_parser("marcar")
    p.add_argument("pasta")
    p.add_argument("evento", choices=EVENTOS)
    p.add_argument("data", nargs="?", help="dd/mm/aaaa (padrão: hoje)")
    sub.add_parser("robo").add_argument("pasta")
    sub.add_parser("gravar").add_argument("sistema", choices=("se_suite", "salesforce"))
    args = ap.parse_args()
    {
        "preparar": cmd_preparar, "relatorio": cmd_relatorio, "status": cmd_status,
        "marcar": cmd_marcar, "robo": cmd_robo, "gravar": cmd_gravar,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
