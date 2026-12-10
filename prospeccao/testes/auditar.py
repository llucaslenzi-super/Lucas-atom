"""
Auditoria da suíte: quebra cada correção de propósito e exige que os testes
peguem. Teste que não falha quando o bug volta não está testando nada.

    python3 testes/auditar.py
"""
import pathlib
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent

# Cada entrada reverte UMA correção ao estado defeituoso de antes.
SABOTAGENS = [
    ("cache guarda falha transitória", "empresaqui",
     "        if http not in (200, 404):\n            return\n", ""),
    ("sócios contam dívidas", "empresaqui",
     'socios = [d for d in numericas if d.get("socios_nome")]',
     'socios = list(numericas)'),
    ("campos *_texto separam por vírgula", "empresaqui",
     r'_SEPARADORES = re.compile(r"[|,;\n]")', r'_SEPARADORES = re.compile(r"[,]")'),
    ("e-mail lixo da fonte passa", "empresaqui",
     "        emails = _emails_validos([e.lower() for e in _lista(",
     "        emails = ([e.lower() for e in _lista("),
    ("Maps guarda só o primeiro item", "apify",
     '"_email": list(item.get("emails") or []),',
     '"_email": (item.get("emails") or [])[:1],'),
    ("casamento aceita nome fraco", "apify",
     'chave_lead="razao_social", minimo=0.62', 'chave_lead="razao_social", minimo=0.20'),
    ("coluna vazia testa chave, não valor", "exportar",
     '    def tem_valor(c):\n        return any(l.get(c) not in (None, "", [], {}, False) or',
     "    def tem_valor(c):\n        return any(c in l or"),
    ("separador do PDF igual ao do CSV", "colunas",
     'SEPARADOR = {"csv": ";", "xlsx": ";", "pdf": " - "}',
     'SEPARADOR = {"csv": ";", "xlsx": ";", "pdf": ";"}'),
    ("teto de CNAE removido", "buscar",
     "        if len(cnae) > MAX_CNAES:", "        if False:"),
    # A que escapou de verdade: a consulta pedindo coluna que o indice enxuto
    # nao carrega. Passou pela suite inteira porque os fixtures eram escritos
    # a mao, com todas as colunas.
    ("consulta pede coluna que o índice não tem", "buscar",
     "  em.razao_social,\n  CASE e.situacao_cadastral",
     "  em.razao_social,\n  e.nome_fantasia,\n  CASE e.situacao_cadastral"),
    ("ordenação referencia coluna inexistente", "buscar",
     'ORDENS = {"cnpj": "cnpj"}',
     'ORDENS = {"cnpj": "cnpj", "contato": "e.email DESC"}'),
    ("portão não confere as colunas da base", "carregar",
     "            faltando = [c for c in queridas if c not in tem]",
     "            faltando = []"),
    # A ordem que o cliente ditou. Trocar as duas primeiras tem de reprovar.
    ("ordem das colunas trocada", "colunas",
     '"cnpj", "razao_social", "nome_fantasia", "contatos", "email",',
     '"razao_social", "cnpj", "nome_fantasia", "contatos", "email",'),
]

# Sabotagens fora de cnpj/: a pasta é escolhida pelo prefixo do módulo.
SABOTAGENS += [
    ("lista deixa de ter 100 no máximo", "servico/fila",
     "TAMANHO_LISTA = 100", "TAMANHO_LISTA = 100000"),
    ("fila volta a ser lista branca de estados", "servico/fila",
     "AND p.status <> 'cancelado'  ",
     "AND p.status IN ('pendente','executando')"),
    ("fatia em erro não impede pedido pronto", "servico/fila",
     'final = "parcial" if resto["falhas"] else "pronto"',
     'final = "pronto"'),
    ("fatia órfã nunca é retomada", "servico/fila",
     "OR (f.status='executando' AND f.iniciada_em < ?))",
     "OR (f.status='executando' AND 1=0))"),
    # Juntar a mais não pode mudar o resultado; juntar a menos, sim.
    ("contagem junta tabela que o filtro não usa", "buscar",
     '    if f.get("porte"):', "    if True:"),
    ("teto de memória igual para carga e serviço", "carregar",
     "FRACAO_SERVICO = 0.12", "FRACAO_SERVICO = 0.45"),
    ("teto do Apify volta a valer só no corpo do Maps", "apify",
     '    if teto_usd:\n        params["maxTotalChargeUsd"]',
     '    if False:\n        params["maxTotalChargeUsd"]'),
    ("custo desconhecido virando zero", "apify",
     '        resumo["custo_usd"] = None', '        resumo["custo_usd"] = 0.0'),
    ("restauração apaga quem foi entregue depois", "entregues",
     "INSERT OR IGNORE INTO entregues ", "INSERT OR REPLACE INTO entregues "),
    ("limpeza apaga pedido que não terminou", "servico/fila",
     "WHERE status IN ('pronto','parcial','cancelado') ",
     "WHERE status IS NOT NULL "),
    # Registro por cliente, decidido em 12/11.
    ("exclusão de entregues volta a ser global", "buscar",
     "AND t.cliente = ?)", ")"),
    ("junta da marcação multiplica a linha", "buscar",
     "FROM ent.entregues WHERE cliente = ? GROUP BY cnpj_basico) ja",
     "FROM ent.entregues WHERE cliente = ?) ja"),
    ("marcação nunca marca nada", "entregues",
     'l["ja_entregue"] = "SIM" if quando else ""',
     'l["ja_entregue"] = ""'),
    # Cidade por codigo: exato, e sem junta a toa.
    ("cidade por codigo volta a casar por parecenca", "buscar",
     'alt.append(f"e.municipio IN ({\',\'.join(\'?\' * len(codigos))})")',
     'alt.append("(" + " OR ".join(["UPPER(m.descricao) LIKE ?"] * len(codigos)) + ")")'),
    ("junta de municipios volta a entrar sempre", "buscar",
     "    if any(not str(x).strip().isdigit()",
     "    if True or any(not str(x).strip().isdigit()"),
    ("pausado volta a contar como pedido terminado", "servico/ponte",
     'EM_ANDAMENTO = ("pendente", "executando", "pausado")',
     'EM_ANDAMENTO = ("pendente", "executando")'),
    # A pausa tem de aparecer em TODO pedido parado, nao so no devolvido.
    ("pausa some dos pedidos em curso", "servico/ponte",
     "                          motivo=parado)", "                          )"),
    ("pausado_desde vira sempre agora", "servico/fila",
     'if valor and not self.ler("pausado_por"):', "if valor:"),
    # O layout de importacao: cabecalho e separador erram em silencio.
    ("importacao perde o pais fixo", "colunas",
     'PAIS_FIXO = "BR"', 'PAIS_FIXO = ""'),
    ("importacao separa multivalor com ponto e virgula", "colunas",
     'SEP_IMPORTAR = "|"', 'SEP_IMPORTAR = ";"'),
    ("importacao troca a ordem das colunas", "colunas",
     '    ("empresa",  "razao_social"),\n    ("cnpj",     "cnpj"),',
     '    ("cnpj",     "cnpj"),\n    ("empresa",  "razao_social"),'),
    # Cancelar para o que falta, e so o que falta.
    ("cancelar joga fora a lista ja pronta", "servico/fila",
     "WHERE pedido_id=? AND status='pendente'",
     "WHERE pedido_id=?"),
    ("ponte deixa de executar o cancelamento pedido na tela", "servico/ponte",
     "    cancelar(fila)\n    puxar(fila)", "    puxar(fila)"),
    # A pesquisa repetida tem de ANDAR, nao devolver as mesmas marcadas.
    ("ordem volta a ignorar quem ja foi entregue", "buscar",
     'ORDEM_MARCADA = "ja_entregue, cnpj"', 'ORDEM_MARCADA = "cnpj"'),
    # Fechar o pedido no n8n volta a ser tiro unico: cartao gira para sempre.
    # O fechamento conferido a cada pulso. Sem o `fechado_em IS NULL` ele
    # volta a ser tiro único por entrega: um PATCH que falhe deixa o cartão
    # "em curso" para sempre na tela do cliente.
    ("fechamento do pedido volta a ser tiro unico", "servico/ponte",
     '            "  AND chave_idem IS NOT NULL AND fechado_em IS NULL",',
     '            "  AND chave_idem IS NOT NULL AND 1=0",'),
    ("marca como fechado antes de o n8n aceitar", "servico/ponte",
     '    marcar_pedido(linha_n8n, status=p["status"], motivo=p["motivo"] or "")\n'
     "    # S\u00f3 depois de o n8n aceitar",
     '    fila.db.execute("UPDATE pedidos SET fechado_em=\'x\' WHERE id=?", [pedido_id])\n'
     '    marcar_pedido(linha_n8n, status=p["status"], motivo=p["motivo"] or "")\n'
     "    # S\u00f3 depois de o n8n aceitar"),
    # A planilha manda no total, e o andamento que sustenta a barra.
    ("planilha volta a respeitar o total pedido", "servico/ponte",
     "        r = fila.criar(cnpjs, filtro=\"planilha\", formatos=formatos,",
     "        cnpjs = cnpjs[:total]\n"
     "        r = fila.criar(cnpjs, filtro=\"planilha\", formatos=formatos,"),
    ("worker para de gravar o andamento", "servico/worker",
     "            if feitas % 10 == 0 or feitas == len(cnpjs):",
     "            if False:"),
    ("barra passa a medir lead em vez de empresa consultada", "servico/fila",
     "\"SELECT COALESCE(SUM(processadas), 0) andadas,\"",
     "\"SELECT COALESCE(SUM(leads), 0) andadas,\""),
    ("pulso de andamento bate tambem em pedido terminado", "servico/ponte",
     '        f"WHERE status IN ({\',\'.join(\'?\' * len(EM_ANDAMENTO))}) "\n'
     '        "  AND chave_idem IS NOT NULL", EM_ANDAMENTO).fetchall()',
     '        "  WHERE chave_idem IS NOT NULL").fetchall()'),
    # O defeito original: `pausado` tratado como estado final. O pedido
    # entregava 114 empresas e continuava mostrando "pausado" na tela.
    ("pausado volta a ser estado final", "servico/ponte",
     'EM_ANDAMENTO = ("pendente", "executando", "pausado")',
     'EM_ANDAMENTO = ("pendente", "executando")'),
    # A contagem de repetidas, da planilha ate a tela.
    ("worker volta a jogar fora a contagem de repetidas", "servico/worker",
     "leads=len(leads), repetidas=repetidas,", "leads=len(leads), repetidas=0,"),
    ("novas vira copia de empresas", "servico/ponte",
     '"novas": max(0, empresas - repetidas),', '"novas": empresas,'),
    ("pedido fecha no n8n com fatia ainda por entregar", "servico/ponte",
     "    if pendentes:                      # ainda h\u00e1 fatia pronta por entregar",
     "    if False:"),
    ("espelho quebrado derruba a entrega", "servico/ponte",
     "            publicar_entregues(cliente, lote, cnpjs, agora)\n        except Exception as e:",
     "            publicar_entregues(cliente, lote, cnpjs, agora)\n        except ValueError as e:"),
    ("espelho manda o cnpj inteiro no lugar da raiz", "servico/ponte",
     '"raiz": c[:8],', '"raiz": c,'),
    # A ponte. Marcar entregue sem a entrega ter acontecido e o unico
    # estrago irreversivel deste sistema.
    ("ponte marca entregue antes de o n8n aceitar", "servico/ponte",
     "        except Exception as e:\n            _log(f\"{pid}/{n} não entregue",
     "        except Exception as e:\n            pass\n        if False:\n            _log(f\"{pid}/{n} não entregue"),
    ("ponte reenvia a fatia já entregue", "servico/ponte",
     "WHERE f.status='pronto' AND f.entregue_em IS NULL ",
     "WHERE f.status='pronto' "),
    ("ponte não traduz o filtro da API", "servico/ponte",
     "filtro = mod_buscar.normalizar_filtro(json.loads(linha.get(\"filtro\") or \"{}\"))",
     "filtro = json.loads(linha.get(\"filtro\") or \"{}\")"),
    ("pedido impossível fica em laço para sempre", "servico/ponte",
     "PERMANENTES = (ValueError, TypeError, KeyError, base64.binascii.Error)",
     "PERMANENTES = ()"),
]



# A tela. Dezembro/2026: o passo 3 saiu e a conferência virou o rodapé do
# passo 2. Tirar a tela foi o pedido; perder a conferência seria outra coisa,
# porque criar um pedido gasta dinheiro e queima empresas do cliente para
# sempre. Estas sabotagens são o que impede essa troca de acontecer sem aviso.
SABOTAGENS += [
    ("passo 3 volta ao caminho do cliente", "web/app.html",
     '<div class="passo" data-p="2"><span class="bolinha">2</span>'
     '<span class="rotulo">Critérios</span></div>',
     '<div class="passo" data-p="2"><span class="bolinha">2</span>'
     '<span class="rotulo">Critérios</span></div>\n'
     '        <div class="traco"></div>\n'
     '        <div class="passo" data-p="3"><span class="bolinha">3</span>'
     '<span class="rotulo">Confirmar</span></div>'),
    ("aviso de que não volta atrás sai da tela", "web/app.html",
     "<strong>Isto não volta atrás.</strong> As empresas desta entrega",
     "As empresas desta entrega"),
    ("botão que gasta dinheiro acende com formulário inválido", "web/app.html",
     "b.disabled = !!falta", "b.disabled = false"),
    ("a linha de listas que o cliente riscou volta ao resumo", "web/app.html",
     'h += linha("Contatos", "Google Maps e Instagram");',
     'h += linha("Listas de 100", Math.ceil(q / 100));\n'
     '    h += linha("Contatos", "Google Maps e Instagram");'),
    ("serifa itálica volta ao carregamento de fontes", "web/app.html",
     "family=Montserrat:wght@400;500;600;700&display=swap",
     "family=Montserrat:wght@400;500;600;700"
     "&family=Playfair+Display:ital@1&display=swap"),
    # O cinza de apoio sobre o recuo é o par apertado: #666974 dá 4,64:1 e
    # #6a6d78 dá 4,37 — reprova, e a olho nu os dois são o mesmo cinza.
    ("cinza de apoio perde o contraste no recuo", "web/estilo.css",
     "--cinza:     #666974;", "--cinza:     #6a6d78;"),
    ("downloads voltam a ser botão dentro do cartão", "web/app.html",
     '''        h += "<div class='fatia-acoes'><div class='baixas'>"
           + links.join("<span class='sep'>·</span>") + "</div>";''',
     '''        h += "<div class='fatia-acoes'>" + baixar;'''),
    # Classe que não pinta nada não dá erro: só engorda o arquivo até ninguém
    # mais saber o que está vivo. Foram 58 linhas assim.
    ("css morto volta a ficar no arquivo", "web/estilo.css",
     "/* ---------- pílulas ---------- */",
     ".gaveta { margin-top: 10px; }\n\n/* ---------- pílulas ---------- */"),
    # A ficha. Dezembro/2026: o cliente passou a ver as ~74 colunas da
    # planilha sem sair da tela.
    ("servidor volta a cortar as colunas da lista", "n8n/publicar",
     "const idx = [];\n  cab.forEach(function (nome, i) {",
     "const QUER = ['CNPJ'];\n  const idx = [];\n  cab.forEach(function (nome, i) {"),
    ("mapa da ficha vira lista a mao e perde uma coluna", "web/montar",
     '        "de": de,', '        "de": {k: v for k, v in de.items() if k != "Contatos"},'),
    ("bloco do exportador fica sem nome de tela", "web/montar",
     '    "procedencia": "Procedência do dado",', ""),
    # O CNPJ Base tem oito digitos, como AAAAMMDD. Declarar data por COLUNA e
    # nao adivinhar pelo valor e o que impede 20130304 virar 04/03/2013.
    ("coluna de data deixa de ser declarada", "web/montar",
     '        "datas": datas,', '        "datas": {},'),
    ("Escape passa a fechar a lista antes da ficha", "web/app.html",
     'if (!E("ficha").hidden) return fechaFicha();',
     'if (false) return fechaFicha();'),
    ("fechar a lista deixa a ficha orfa na tela", "web/app.html",
     "  function fechaPainel() {\n    fechaFicha();",
     "  function fechaPainel() {"),
    # O corte de colunas: a sabotagem tem de ser um corte DE VERDADE, nao
    # so o nome QUER de volta -- senao ela testa o teste, nao o servidor.
    ("servidor volta a filtrar coluna por nome", "n8n/publicar",
     "    if (n) idx.push({ i: i, nome: n });",
     "    if (n && ['CNPJ', 'Razão Social'].indexOf(n) >= 0)"
     " idx.push({ i: i, nome: n });"),
    # A aba Entregues: nunca respondeu certo ate 12/2026.
    ("aba Entregues volta a responder o payload de pedidos", "n8n/publicar",
     "if (r.acao === 'entregues') {", "if (false) {"),
    ("ramo de entregues deixa de ler o no que busca", "n8n/publicar",
     "const achados = limpa('Lê entregues')", "const achados = [].concat("),
]

def _arquivo(mod):
    """
    `servico/ponte` vem da raiz; `colunas` e os outros, de cnpj/.
    Um nome que já traz extensão (`web/app.html`) vale como caminho literal —
    a tela também tem correções que podem voltar atrás em silêncio.
    """
    if "." in pathlib.PurePath(mod).name:
        return RAIZ / mod
    direto = RAIZ / f"{mod}.py"
    return direto if "/" in mod or direto.exists() else RAIZ / "cnpj" / f"{mod}.py"


def _limpar_bytecode():
    """Sem isso a auditoria se contamina: o .pyc da rodada anterior sobrevive."""
    for d in RAIZ.rglob("__pycache__"):
        shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(RAIZ / ".pytest_cache", ignore_errors=True)


def _suite_falha() -> bool:
    _limpar_bytecode()
    r = subprocess.run([sys.executable, "-m", "pytest", "testes/", "-q", "--no-header",
                        "-p", "no:cacheprovider"], cwd=RAIZ, capture_output=True, text=True)
    return r.returncode != 0


def main() -> int:
    arquivos = {m: _arquivo(m) for _, m, _, _ in SABOTAGENS}
    original = {m: p.read_text() for m, p in arquivos.items()}

    if _suite_falha():
        print("A suíte já falha com o código íntegro. Corrija antes de auditar.")
        return 2

    print(f"{'SABOTAGEM':44} VEREDITO")
    print("-" * 64)
    pegos = []
    try:
        for nome, mod, alvo, troca in SABOTAGENS:
            s = original[mod]
            if alvo not in s:
                print(f"{nome:44} ALVO SUMIU — auditoria desatualizada")
                continue
            arquivos[mod].write_text(s.replace(alvo, troca, 1))
            ok = _suite_falha()
            arquivos[mod].write_text(s)
            pegos.append(ok)
            print(f"{nome:44} {'pegou' if ok else '*** PASSOU DESPERCEBIDO ***'}")
    finally:
        for m, p in arquivos.items():
            p.write_text(original[m])
        _limpar_bytecode()

    print("-" * 64)
    print(f"  {sum(pegos)}/{len(pegos)} sabotagens detectadas")
    assert not _suite_falha(), "código não restaurou"
    print("  código restaurado e suíte verde")
    return 0 if all(pegos) else 1


if __name__ == "__main__":
    sys.exit(main())
