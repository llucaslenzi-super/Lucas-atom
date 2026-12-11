"""Gera o Relatório de Consultoria no layout do modelo Sebrae/SC (.docx)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CINZA = "D9D9D9"
FONTE = "Calibri"
LARGURA = Cm(17.0)  # A4 menos margens de 2 cm

NOTA_HORAS = (
    "* O total de horas descrito acima corresponde ao total de horas dedicadas ao serviço "
    "realizado e que compõem esse relatório, logo, corresponde ao total de horas a ser pago."
)


class ErroRelatorio(Exception):
    pass


def validar(contrato: dict, atividades: dict) -> list[str]:
    """Erros bloqueiam a geração; avisos só aparecem no terminal."""
    erros, avisos = [], []
    itens = atividades.get("atividades") or []
    if not itens:
        erros.append("atividades.json não tem nenhuma atividade.")
    for i, a in enumerate(itens, 1):
        if not a.get("titulo") or not a.get("descricao"):
            erros.append(f"Atividade {i} sem título ou descrição.")
        if not isinstance(a.get("horas"), (int, float)) or a["horas"] <= 0:
            erros.append(f"Atividade {i} sem horas válidas.")
        if not a.get("evidencias"):
            avisos.append(f"Atividade {i} ({a.get('titulo', '?')}) não tem evidência anotada.")
    for campo in ("numero_relatorio", "periodo_inicio", "periodo_fim", "data"):
        if not atividades.get(campo):
            erros.append(f"Falta '{campo}' em atividades.json.")
    for bloco, campos in (
        ("empresa", ("razao_social", "profissional", "telefone", "email")),
        ("cliente", ("nome", "cpf", "empresa", "cnpj")),
    ):
        for c in campos:
            if not (contrato.get(bloco) or {}).get(c):
                erros.append(f"Falta '{bloco}.{c}' em contrato.json.")
    previstas = atividades.get("horas_previstas")
    total = sum(a.get("horas", 0) for a in itens)
    if previstas and total != previstas:
        avisos.append(f"Soma das atividades = {fmt_h(total)}, mas a parcela prevê {fmt_h(previstas)}.")
    if erros:
        raise ErroRelatorio("\n".join(erros))
    return avisos


def fmt_h(h: float, pad: bool = False) -> str:
    if float(h).is_integer():
        return f"{int(h):02d}h" if pad else f"{int(h)}h"
    return f"{h:g}h".replace(".", ",")


def _sombrear(cell, cor=CINZA):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def _sem_bordas(tabela):
    tblPr = tabela._tbl.tblPr
    bordas = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "nil")
        bordas.append(el)
    tblPr.append(bordas)


def _run(par, texto, negrito=False, tam=10, italico=False, cor=None):
    r = par.add_run(texto)
    r.bold = negrito
    r.italic = italico
    r.font.size = Pt(tam)
    r.font.name = FONTE
    if cor:
        r.font.color.rgb = RGBColor.from_string(cor)
    return r


def _par(cell_ou_doc, alinhar=None, antes=0, depois=0):
    if hasattr(cell_ou_doc, "paragraphs") and len(cell_ou_doc.paragraphs) == 1 and not cell_ou_doc.paragraphs[0].text:
        p = cell_ou_doc.paragraphs[0]
    else:
        p = cell_ou_doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(antes)
    pf.space_after = Pt(depois)
    if alinhar is not None:
        p.alignment = alinhar
    return p


def _rotulo(cell, rotulo, valor, tab_rotulo=None, tab_valor=None):
    """'Rótulo: valor' e, opcionalmente, um segundo par na mesma linha via tabulação."""
    p = _par(cell, None, 1.5, 1.5)
    _run(p, f"{rotulo}: ", negrito=True)
    _run(p, valor)
    if tab_rotulo:
        p.paragraph_format.tab_stops.add_tab_stop(Cm(5.6))
        _run(p, "\t")
        _run(p, f"{tab_rotulo}: ", negrito=True)
        _run(p, tab_valor or "")
    return p


def _tabela(doc, linhas, larguras_cm=(17.0,)):
    t = doc.add_table(rows=linhas, cols=len(larguras_cm))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, w in enumerate(larguras_cm):  # grade + cada célula (Word e LibreOffice leem lugares diferentes)
        t.columns[i].width = Cm(w)
        for row in t.rows:
            row.cells[i].width = Cm(w)
    return t


def _cabecalho(cell, texto):
    _sombrear(cell)
    _run(_par(cell, WD_ALIGN_PARAGRAPH.CENTER, 1.5, 1.5), texto, negrito=True)


def _espaco(doc, tam=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    _run(p, "", tam=tam)


def gerar(contrato: dict, atividades: dict, destino: Path, logo: Path | None = None) -> Path:
    emp, cli = contrato["empresa"], contrato["cliente"]
    itens = atividades["atividades"]
    total = sum(a["horas"] for a in itens)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(1.5)
    normal = doc.styles["Normal"]
    normal.font.name = FONTE
    normal.font.size = Pt(10)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONTE)
    normal.paragraph_format.space_after = Pt(0)

    # Cabeçalho: logo + título
    t = _tabela(doc, 1, (5.0, 12.0))
    c_logo, c_tit = t.rows[0].cells
    p = _par(c_logo, WD_ALIGN_PARAGRAPH.CENTER, 4, 4)
    if logo and logo.exists():
        p.add_run().add_picture(str(logo), width=Cm(4.2))
    else:
        _run(p, "SEBRAE", negrito=True, tam=24, cor="1F5FAD")
    _sombrear(c_tit)
    c_tit.vertical_alignment = 1  # centro
    _run(_par(c_tit, WD_ALIGN_PARAGRAPH.CENTER), "RELATÓRIO DE CONSULTORIA", negrito=True, tam=15)
    _espaco(doc, 10)

    # Identificação
    t = _tabela(doc, 3, (8.5, 8.5))
    p = _par(t.rows[0].cells[1])
    _run(p, "N° do Relatório: ", negrito=True)
    _run(p, f"{int(atividades['numero_relatorio']):02d}")
    for i, (rot, val) in enumerate(
        (
            ("Código da Contratação", f"{contrato['codigo_contratacao']}."),
            (
                "Período das atividades executadas neste relatório",
                f" {atividades['periodo_inicio']} a {atividades['periodo_fim']}",
            ),
        ),
        start=1,
    ):
        cel = t.rows[i].cells[0].merge(t.rows[i].cells[1])
        _rotulo(cel, rot, val)
    _espaco(doc)

    # Dados da empresa
    t = _tabela(doc, 5)
    _cabecalho(t.rows[0].cells[0], "DADOS DA EMPRESA")
    _rotulo(t.rows[1].cells[0], "Razão Social", emp["razao_social"])
    _rotulo(t.rows[2].cells[0], "Profissional indicado prestador do serviço", emp["profissional"])
    _rotulo(t.rows[3].cells[0], "Telefone Celular", emp["telefone"])
    _rotulo(t.rows[4].cells[0], "E-mail", emp["email"])
    _espaco(doc)

    # Dados do cliente
    t = _tabela(doc, 6)
    _cabecalho(t.rows[0].cells[0], "DADOS DO CLIENTE")
    _rotulo(t.rows[1].cells[0], "Nome", f" {cli['nome']}", "CPF", cli["cpf"])
    _rotulo(t.rows[2].cells[0], "Data de nascimento", cli.get("nascimento", ""))
    _rotulo(t.rows[3].cells[0], "Telefone Celular", cli.get("telefone", ""), "E-mail", cli.get("email", ""))
    _rotulo(t.rows[4].cells[0], "Empresa", cli["empresa"])
    _rotulo(t.rows[5].cells[0], "CNPJ", cli["cnpj"])
    _espaco(doc)

    # Execução do trabalho
    t = _tabela(doc, 5, (9.8, 7.2))
    _cabecalho(t.rows[0].cells[0].merge(t.rows[0].cells[1]), "EXECUÇÃO DO TRABALHO")
    _rotulo(t.rows[1].cells[0], "Horas executadas comprovadas neste relatório", fmt_h(total))
    _rotulo(t.rows[1].cells[1], "Horas a executar (se houver)", fmt_h(atividades.get("horas_a_executar", 0), pad=True))
    _cabecalho(t.rows[2].cells[0].merge(t.rows[2].cells[1]), "DESCRIÇÃO DAS ATIVIDADES EXECUTADAS")
    corpo = t.rows[3].cells[0].merge(t.rows[3].cells[1])
    J = WD_ALIGN_PARAGRAPH.JUSTIFY
    if atividades.get("introducao"):
        _run(_par(corpo, J, 2, 4), atividades["introducao"])
    for i, a in enumerate(itens, 1):
        _run(_par(corpo, None, 4, 1), f"{i}. {a['titulo']} ({fmt_h(a['horas'])})", negrito=True)
        _run(_par(corpo, J, 0, 2), a["descricao"])
    tot = t.rows[4].cells[0].merge(t.rows[4].cells[1])
    _cabecalho(tot, f"Total: {fmt_h(total)}")
    p = doc.add_paragraph()
    _run(p, NOTA_HORAS, italico=True, tam=8)
    _espaco(doc, 10)

    # Outras demandas
    t = _tabela(doc, 2)
    _cabecalho(t.rows[0].cells[0], "IDENTIFICAÇÃO DE OUTRAS DEMANDAS DO CLIENTE, NOVO ATENDIMENTO OU CONTINUIDADE*")
    t.rows[1].height = Cm(2.6)
    if atividades.get("outras_demandas"):
        _run(_par(t.rows[1].cells[0], J), atividades["outras_demandas"])
    _espaco(doc, 8)

    _run(_par(doc), f"Data: {atividades['data']}", negrito=True, tam=9)
    _run(_par(doc, None, 6, 0), "Li e estou de acordo com o descrito acima.", negrito=True, tam=9)
    _espaco(doc, 30)

    # Assinaturas
    t = doc.add_table(rows=1, cols=2)
    _sem_bordas(t)
    for cel, papel, nome, empresa in (
        (t.rows[0].cells[0], "Consultor", emp.get("assinante", emp["profissional"]), emp["razao_social"]),
        (t.rows[0].cells[1], "Cliente", cli["nome"], cli["empresa"]),
    ):
        C = WD_ALIGN_PARAGRAPH.CENTER
        _run(_par(cel, C), "_" * 42, tam=9)
        _run(_par(cel, C), f"Assinatura do {papel}", tam=9)
        _run(_par(cel, C), f"Nome: {nome}", tam=9)
        _run(_par(cel, C), f"Empresa: {empresa}", tam=9)

    destino.parent.mkdir(parents=True, exist_ok=True)
    doc.save(destino)
    return destino
