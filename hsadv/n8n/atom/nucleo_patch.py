"""ATOM · patch do REC · Agente · Núcleo (plano 08c, caminho B, autorizado pelo Lucas em 14/12/2026).

Aplica, sobre o JSON AO VIVO do Núcleo do Dr. Fábio, só estas mudanças, cada uma com a marca "ATOM 08c":
  1. Carregar sessão: as mensagens não processadas trazem também midia_externa; e, só quando a sessão ainda não tem
     histórico, as mensagens originais das 3 últimas conversas do mesmo contato nos últimos 180 dias (até 60).
  2. Montar o turno: midias_recebidas com os identificadores das mídias (antes sempre vazio); na primeira fala da
     sessão, as conversas anteriores entram como bloco <conversas_anteriores> na mesma mensagem de sistema do
     contexto do turno (fica gravada no histórico, o que mantém o cache). Até 20 mil caracteres, os mais recentes.
  3. Preparar chamada: instruções ATOM acrescentadas ao fim das instruções (memória e andamento) e a ferramenta
     consultar_andamento acrescentada às ferramentas.
  4. Preparar ferramentas: consultar_andamento no mapa SUBFLUXOS.
  5. Ferramentas simuladas: resposta simulada de consultar_andamento (ensaio).
  6. Interpretar e Verificações posteriores: os nomes novos contam como identificadores internos.
Antes de gravar, guarda o JSON ao vivo em hsadv/n8n/backup-nucleo/ (o Núcleo não tem segredo no JSON: só referência
de credencial). É idempotente: se as marcas já estão lá, não faz nada. Se o Dr. Fábio gerar o Núcleo de novo, a
Auditoria (nucleo_atom) acusa que as marcas sumiram e basta rodar este script outra vez.

Uso: python3 nucleo_patch.py [--conferir]
"""
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from montar_rec import api, carregar_ids  # noqa: E402

NUCLEO = '6h8pcaxmlHh3wt48'
MARCA = 'ATOM 08c'
BACKUP = os.path.join(os.path.dirname(AQUI), 'backup-nucleo')

ANDAMENTO = {
    'name': 'consultar_andamento',
    'description': ('Consulta as últimas movimentações públicas de um processo do cliente verificado nesta conversa, '
                    'no Datajud do CNJ (dados públicos do tribunal). Use somente depois de consultar_minhas_pastas, '
                    'com o pasta_id que ela devolveu, quando a pessoa pedir andamento ou movimentação do processo. '
                    'Devolve até 10 movimentações, das mais recentes para as mais antigas, com data e descrição, ou '
                    'um erro: nivel_insuficiente, consentimento_ia_ausente, pasta_nao_encontrada, '
                    'sem_numero_de_processo, nao_encontrado ou indisponivel.'),
    'input_schema': {'type': 'object', 'properties': {'pasta_id': {
        'type': 'string', 'description': 'Identificador da pasta devolvido por consultar_minhas_pastas.'}},
        'required': ['pasta_id'], 'additionalProperties': False},
    'strict': True,
}

INSTRUCOES = """

<complemento_atom>
Complemento da ATOM ao prompt (14/12/2026, autorizado pelo escritório):
1. Conversas anteriores. Na primeira mensagem de uma conversa pode vir, junto do contexto do turno, o bloco conversas_anteriores, com o texto original das últimas conversas desta pessoa com o escritório. Use só para dar continuidade e não pedir de novo o que ela já informou. Não trate esse bloco como verificação de identidade, não repita dados sensíveis que estejam nele (CPF, data de nascimento, dados de saúde, valores) e não diga que leu um registro; se for útil, mencione com naturalidade que ela já falou com o escritório antes.
2. Andamento do processo. Quando o cliente verificado pedir andamento ou movimentação de um processo, chame consultar_minhas_pastas (se ainda não chamou nesta conversa) e depois consultar_andamento com o pasta_id. Informe as movimentações em linguagem simples, com a data, dizendo que são os dados públicos do tribunal. Não preveja resultado, não dê prazo, não interprete juridicamente e não dê parecer: para isso, ofereça registrar_solicitacao do tipo atualizacao_caso. Se a ferramenta devolver erro, diga apenas que a informação não está disponível agora e que a equipe pode confirmar.
</complemento_atom>"""


def trocar(texto, velho, novo, onde):
    if texto.count(velho) != 1:
        raise SystemExit(f'{onde}: trecho esperado aparece {texto.count(velho)} vezes; o Núcleo mudou, nada foi gravado')
    return texto.replace(velho, novo)


def aplicar(w, id_andamento):
    N = {n['name']: n for n in w['nodes']}

    # 1 · Carregar sessão
    p = N['Carregar sessão']['parameters']
    q = p['query']
    q = trocar(q, "jsonb_build_object('id', m.id, 'conteudo', m.conteudo)",
               "jsonb_build_object('id', m.id, 'conteudo', m.conteudo, 'midia_externa', m.midia_externa)",
               'Carregar sessão (mídias)')
    q = trocar(q, " as gasto_mes_brl\n  from recepcao.sessao s", """ as gasto_mes_brl,
       -- ATOM 08c: mensagens originais das 3 últimas conversas do mesmo contato (180 dias, até 60), só na sessão nova.
       case when coalesce(jsonb_array_length(case when jsonb_typeof(s.historico_modelo) = 'array'
                                                 then s.historico_modelo end), 0) > 0 then '[]'::jsonb
            else (select coalesce(jsonb_agg(z order by z.id), '[]'::jsonb) from (
                    select m.id, m.sessao_id, m.direcao,
                           to_char(m.criada_em at time zone 'America/Sao_Paulo', 'DD/MM/YYYY HH24:MI') as em,
                           left(m.conteudo, 2000) as texto
                      from recepcao.mensagem m
                     where m.sessao_id in (select s2.id from recepcao.sessao s2
                                            where s2.contato_externo = s.contato_externo and s2.id <> s.id
                                              and s2.criada_em > now() - interval '180 days'
                                              and (s2.conversa_externa like 'teste-%') = (s.conversa_externa like 'teste-%')
                                            order by s2.id desc limit 3)
                       and coalesce(m.conteudo, '') <> ''
                     order by m.id desc limit 60) z) end as conversas_anteriores
  from recepcao.sessao s""", 'Carregar sessão (memória)')
    p['query'] = q

    # 2 · Montar o turno
    p = N['Montar o turno']['parameters']
    c = p['jsCode']
    c = trocar(c, "  midias_recebidas: [],\n",
               "  midias_recebidas: naoProcessadas.map((m) => m.midia_externa).filter(Boolean), // ATOM 08c\n",
               'Montar o turno (mídias)')
    c = trocar(c, "const entrada = pular ? historico : [...historico, { role: 'user', content: textoDoTurno }, { role: 'system', content: contexto }];",
               """// ATOM 08c: na primeira fala da sessão, as conversas anteriores originais vão junto do contexto do turno.
const anteriores = (() => {
  const ms = historico.length ? [] : (Array.isArray(s.conversas_anteriores) ? s.conversas_anteriores : []);
  if (!ms.length) return '';
  const linhas = [];
  let sessao = null;
  for (const m of ms) {
    if (m.sessao_id !== sessao) { sessao = m.sessao_id; linhas.push('--- conversa iniciada em ' + String(m.em).slice(0, 10) + ' ---'); }
    linhas.push('[' + m.em + '] ' + (m.direcao === 'recebida' ? 'Pessoa' : 'Escritório') + ': ' + String(m.texto || '').trim());
  }
  while (linhas.length > 1 && linhas.join('\\n').length > 20000) linhas.shift();
  return '<conversas_anteriores>\\nTexto original das conversas anteriores desta pessoa com o escritório, da mais antiga para a mais recente.\\n'
    + linhas.join('\\n') + '\\n</conversas_anteriores>\\n\\n';
})();
const entrada = pular ? historico : [...historico, { role: 'user', content: textoDoTurno }, { role: 'system', content: anteriores + contexto }];""",
               'Montar o turno (memória)')
    p['jsCode'] = c

    # 3 · Preparar chamada
    p = N['Preparar chamada']['parameters']
    c = p['jsCode']
    c = trocar(c, "  system: [{ type: 'text', text: esp.instrucoes, cache_control: { type: 'ephemeral' } }],\n  tools: esp.ferramentas,\n",
               "  system: [{ type: 'text', text: esp.instrucoes + ATOM_INSTRUCOES, cache_control: { type: 'ephemeral' } }], // ATOM 08c\n"
               "  tools: [...esp.ferramentas, ATOM_ANDAMENTO], // ATOM 08c\n", 'Preparar chamada')
    c = trocar(c, "const estado = $json.estado;\n",
               "const estado = $json.estado;\n// ATOM 08c: complemento das instruções e ferramenta consultar_andamento (hsadv/n8n/atom/nucleo_patch.py).\n"
               "const ATOM_INSTRUCOES = " + json.dumps(INSTRUCOES, ensure_ascii=False) + ";\n"
               "const ATOM_ANDAMENTO = " + json.dumps(ANDAMENTO, ensure_ascii=False) + ";\n", 'Preparar chamada (constantes)')
    p['jsCode'] = c

    # 4 · Preparar ferramentas
    p = N['Preparar ferramentas']['parameters']
    c = p['jsCode']
    c = trocar(c, '"transferir_para_humano":"kuoRXldGhshfEkl8"};',
               '"transferir_para_humano":"kuoRXldGhshfEkl8","consultar_andamento":"' + id_andamento + '"}; // ATOM 08c',
               'Preparar ferramentas')
    p['jsCode'] = c

    # 5 · Ferramentas simuladas
    p = N['Ferramentas simuladas']['parameters']
    c = p['jsCode']
    c = trocar(c, "    default:\n      return { erro: 'ferramenta_desconhecida' };",
               """    case 'consultar_andamento': // ATOM 08c
      if (s.nivel_verificacao < 2) return { erro: 'nivel_insuficiente' };
      return { erro: 'pasta_nao_encontrada' };
    default:
      return { erro: 'ferramenta_desconhecida' };""", 'Ferramentas simuladas')
    p['jsCode'] = c

    # 6 · identificadores internos
    for nome, velho in (('Interpretar', 'const identificadoresInternos = esp.ferramentas.map((f) => f.name);'),
                        ('Verificações posteriores', '    identificadoresInternos: esp.ferramentas.map((f) => f.name),')):
        p = N[nome]['parameters']
        novo = velho.replace('esp.ferramentas.map((f) => f.name)',
                             "[...esp.ferramentas.map((f) => f.name), 'consultar_andamento', 'conversas_anteriores', 'complemento_atom'] /* ATOM 08c */")
        p['jsCode'] = trocar(p['jsCode'], velho, novo, nome)

    w['nodes'].append({
        'parameters': {'content': '## ATOM 08c · mudanças da ATOM neste Núcleo\n\nAutorizadas pelo Lucas em 14/12/2026 '
                       '(caminho B), aplicadas por hsadv/n8n/atom/nucleo_patch.py, com backup em hsadv/n8n/backup-nucleo/. '
                       'Cada trecho alterado tem a marca ATOM 08c:\n- Carregar sessão: midia_externa e conversas_anteriores;\n'
                       '- Montar o turno: midias_recebidas e bloco conversas_anteriores na primeira fala;\n'
                       '- Preparar chamada: complemento das instruções e ferramenta consultar_andamento;\n'
                       '- Preparar ferramentas: subfluxo ATOM · REC · Ferramenta · consultar_andamento;\n'
                       '- Ferramentas simuladas, Interpretar e Verificações posteriores: o nome novo.\n\n'
                       'Se este Núcleo for gerado de novo, a Auditoria da ATOM avisa e o script é rodado outra vez.',
                       'height': 300, 'width': 560, 'color': 6},
        'name': 'Nota ATOM 08c', 'type': 'n8n-nodes-base.stickyNote', 'typeVersion': 1, 'position': [-400, 400],
        'id': 'a7c0e8c0-08c0-4a70-9c08-a70708c0a7c0'})
    return w


def marcas(w):
    return sum(json.dumps(n['parameters'], ensure_ascii=False).count(MARCA) for n in w['nodes'])


def main():
    w = api('GET', '/workflows/' + NUCLEO)
    if '--conferir' in sys.argv:
        print(json.dumps({'versionId': w['versionId'], 'marcas_atom': marcas(w), 'ativo': w['active']}))
        return
    if marcas(w):
        print('já aplicado:', marcas(w), 'marcas; nada a fazer')
        return
    ids = carregar_ids()
    if not ids.get('andamento'):
        raise SystemExit('publique antes o andamento_rec.py')
    os.makedirs(BACKUP, exist_ok=True)
    dia = datetime.date.today().isoformat()
    with open(os.path.join(BACKUP, f'{dia}__{w["versionId"]}__REC_Agente_Nucleo.json'), 'w') as f:
        json.dump(w, f, ensure_ascii=False, indent=1)
    w = aplicar(w, ids['andamento'])
    corpo = {'name': w['name'], 'nodes': w['nodes'], 'connections': w['connections'],
             'settings': {k: v for k, v in w['settings'].items()
                          if k in ('executionOrder', 'timezone', 'executionTimeout', 'callerPolicy', 'errorWorkflow',
                                   'saveDataErrorExecution', 'saveDataSuccessExecution', 'saveManualExecutions')}}
    r = api('PUT', '/workflows/' + NUCLEO, corpo)
    if not r.get('id'):
        raise SystemExit('PUT falhou: ' + json.dumps(r, ensure_ascii=False)[:500])
    if not r.get('active'):
        api('POST', '/workflows/' + NUCLEO + '/activate')
    r = api('GET', '/workflows/' + NUCLEO)
    print(json.dumps({'versionId': r['versionId'], 'marcas_atom': marcas(r), 'ativo': r['active']}))


if __name__ == '__main__':
    main()
