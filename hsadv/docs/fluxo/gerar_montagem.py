"""Gera o fluxograma "como o agente está montado hoje" (feito, aguardando, planejado) em SVG e HTML.
Uso: python3 gerar_montagem.py  -> fluxo-montagem-20261217.svg / .html na mesma pasta."""
import os

W, H = 1200, 1880
S = {  # fill, stroke, título, sub, tracejado
    'ok': ('#e3f4ee', '#7cc0a5', '#0f5132', '#2f7a5c', False),
    'espera': ('#fff4d6', '#d6b24a', '#6b5310', '#8a6d1a', False),
    'plano': ('#f0eee9', '#a8a39a', '#4a463f', '#6b665d', True),
    'decisao': ('#faeedd', '#a0661f', '#6b4110', '#8a5a22', False),
    'humano': ('#fbeaea', '#c9645c', '#8a1f17', '#a8463e', False),
}
out = []


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def box(x, y, w, h, titulo, subs=(), st='ok', tam=18):
    f, s, ct, cs, tr = S[st]
    da = ' stroke-dasharray="7 5"' if tr else ''
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{f}" stroke="{s}" stroke-width="1.6"{da}/>')
    linhas = titulo.split('\n')
    total = len(linhas) * 23 + len(subs) * 19
    cy = y + h / 2 - total / 2 + 11
    for t in linhas:
        out.append(f'<text x="{x + w / 2}" y="{cy}" fill="{ct}" font-size="{tam}" font-weight="600" text-anchor="middle" dominant-baseline="central">{esc(t)}</text>')
        cy += 23
    for t in subs:
        peso = ' font-weight="700"' if t.isupper() or t.startswith(('FEITO', 'PLANEJADO', 'FALTA', 'PRONTO')) else ''
        out.append(f'<text x="{x + w / 2}" y="{cy - 2}" fill="{cs}" font-size="14"{peso} text-anchor="middle" dominant-baseline="central">{esc(t)}</text>')
        cy += 19


def seta(d, tracejada=False):
    da = ' stroke-dasharray="6 6"' if tracejada else ''
    out.append(f'<path d="{d}" fill="none" stroke="#8b8b8b" stroke-width="1.6"{da} marker-end="url(#a)"/>')


def txt(x, y, t, anc='middle', cor='#444', tam=15, peso=''):
    out.append(f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tam}" {peso} text-anchor="{anc}" dominant-baseline="central">{esc(t)}</text>')


txt(600, 28, 'Agente de recepção HSADV · como está montado hoje (17/12/2026)', tam=22, cor='#2b2925', peso='font-weight="700"')

# Entrada
box(390, 60, 420, 70, 'Mensagem chega no WhatsApp', ['número do escritório · Evolution', ], 'ok')
seta('M600,130 L600,160')
box(300, 160, 600, 105, 'Porteiro da ATOM', ['junta as mensagens · só números liberados (hoje: o de teste)',
                                             'áudio → pede para escrever · limite por hora · teto R$ 50/mês', 'FEITO'], 'ok')
seta('M600,265 L600,295')
box(330, 295, 540, 85, 'Agente lê a conversa', ['Claude + memória das conversas anteriores', 'FEITO'], 'ok')
seta('M600,380 L600,410')
box(445, 410, 310, 80, 'Já é cliente?', ['pelo telefone no AutoJur'], 'decisao')

# Humano (tracejado em qualquer etapa)
seta('M870,337 L1165,337 L1165,1455 L905,1455', True)
txt(1018, 320, 'pede humano · assunto difícil · falha', tam=14)
txt(1018, 352, 'em qualquer etapa', tam=14)

# Cliente (esquerda)
seta('M445,450 L45,450 L45,1268 L85,1268')
txt(245, 434, 'Sim')
for y in (600, 727, 853, 980):
    seta(f'M45,{y} L75,{y}')
box(75, 545, 460, 110, 'Validar identidade', ['nasc. · 3 díg. CPF · nº do processo',
                                               'FALTA: data de nascimento (sua planilha)'], 'espera')
box(75, 682, 460, 90, 'Consultar processo e movimentação', ['pelo Datajud (CNJ) · FEITO'], 'ok')
box(75, 798, 460, 110, 'Pedido para o advogado', ['vira tarefa no AutoJur p/ advogado da pasta',
                                                   'FEITO · em modo teste (falta seu "pode")'], 'espera')
box(75, 925, 460, 110, 'Enviar documentos', ['arquivos vão para o GED + tarefa', 'FEITO · em modo teste'], 'espera')

# Novo contato (direita)
seta('M690,490 L690,515 L865,515 L865,545')
txt(778, 500, 'Não')
box(635, 545, 460, 100, 'Triagem', ['explicar o caso · coletar dados · relatar', 'FEITO'], 'ok')
seta('M865,645 L865,675')
box(715, 675, 300, 75, 'Só dúvida ou necessidade?', [], 'decisao')
seta('M760,750 L760,800')
txt(750, 775, 'dúvida', anc='end')
seta('M975,750 L975,800')
txt(985, 775, 'necessidade', anc='start')
box(635, 800, 245, 130, 'Avisar que a\nconsulta pode\nser cobrada', ['FEITO'], 'ok')
box(895, 800, 200, 130, 'Pasta de\nprospecção +\ntarefa p/ Cristiane', ['FEITO · modo teste'], 'espera', tam=17)
seta('M757,930 L757,1105')
seta('M995,930 L995,1105')
txt(1005, 1020, 'quer agendar?', anc='start', tam=14)

# Agendamento
out.append('<rect x="65" y="1105" width="1045" height="230" rx="12" fill="#fffbea" stroke="#d6b24a" stroke-width="1.4" stroke-dasharray="7 6"/>')
txt(85, 1128, 'Agendamento — cliente e não cliente', anc='start', cor='#7a5d12', tam=16)
box(85, 1150, 320, 160, 'Sugerir 3 horários', ['dias de cada advogado', 'menos a agenda do AutoJur',
                                                 'FEITO · confirme: agenda', 'é só no AutoJur?'], 'espera')
seta('M405,1230 L435,1230')
box(435, 1150, 320, 160, 'Pré-agendar', ['avisa que é pré-agendamento', 'local: sala de reuniões', 'FEITO'], 'ok')
seta('M755,1230 L785,1230')
box(785, 1150, 305, 160, 'Advogado confirma\npelo link', ['vai para a agenda dele', '+ WhatsApp ao cliente',
                                                          'FEITO · modo teste'], 'espera')

# Humano
box(295, 1405, 610, 105, 'Passar para a equipe (atendente humano)', ['agente avisa o cliente e cria tarefa p/ Cristiane',
                                                                      'FEITO · tarefa em modo teste'], 'humano')

# Em volta de tudo
txt(600, 1560, 'Em volta de tudo', tam=20, cor='#2b2925', peso='font-weight="700"')
cel = [
    ('Avisos para a equipe', ['queda do WhatsApp · erros', 'resumo diário 18h', 'FEITO'], 'ok'),
    ('Registro de tudo', ['auditoria completa', 'das conversas', 'FEITO'], 'ok'),
    ('Retomada e lembrete', ['cliente sumiu / lembrar', 'da consulta', 'PRONTO · falta ligar'], 'espera'),
    ('Aviso por e-mail', ['se o WhatsApp cair', '(qual e-mail?)', 'PLANEJADO'], 'plano'),
    ('Nascimento via API', ['depois da planilha,', 'direto do AutoJur', 'PLANEJADO'], 'plano'),
    ('Testes reais', ['do (47) 3150-0486', 'T05 · T20 · T22', 'PLANEJADO'], 'plano'),
    ('Abrir ao público', ['depois dos testes reais', '', 'PLANEJADO'], 'plano'),
    ('Painel (interface)', ['tela para a equipe', 'acompanhar', 'PLANEJADO'], 'plano'),
]
for i, (t, sb, st) in enumerate(cel):
    x = 60 + (i % 4) * 275
    y = 1590 + (i // 4) * 130
    box(x, y, 255, 112, t, [s for s in sb if s], st, tam=17)

# Legenda
leg = [('ok', 'Feito e funcionando'), ('espera', 'Feito, falta você liberar / ligar'), ('plano', 'Planejado'),
       ('decisao', 'Decisão'), ('humano', 'Humano')]
x = 70
for st, t in leg:
    f, s, *_r, tr = S[st]
    da = ' stroke-dasharray="4 3"' if tr else ''
    out.append(f'<rect x="{x}" y="1847" width="22" height="22" rx="4" fill="{f}" stroke="{s}" stroke-width="1.5"{da}/>')
    txt(x + 32, 1858, t, anc='start', tam=15, cor='#333')
    x += 32 + len(t) * 8 + 40

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Inter, \'Segoe UI\', \'DejaVu Sans\', Arial, sans-serif">'
       '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
       '<path d="M0,1 L9,5 L0,9" fill="none" stroke="#8b8b8b" stroke-width="1.6"/></marker></defs>'
       f'<rect width="{W}" height="{H}" fill="#f7f7f5"/>' + '\n'.join(out) + '</svg>')
aqui = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(aqui, 'fluxo-montagem-20261217.svg'), 'w').write(svg)
open(os.path.join(aqui, 'fluxo-montagem-20261217.html'), 'w').write(
    '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>Montagem do agente hoje</title><style>body{margin:0;background:#f7f7f5;display:flex;justify-content:center}'
    'svg{width:100%;max-width:1200px;height:auto}</style></head><body>' + svg + '</body></html>')
print('ok')
