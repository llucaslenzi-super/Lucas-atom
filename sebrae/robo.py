"""Robô de navegador: tu loga, aperta ▶ e ele segue o roteiro.

O navegador usa um perfil próprio em ~/.sebrae-robo/perfil, então o login
(inclusive 2FA) costuma ficar salvo entre uma execução e outra. Senha nenhuma
passa por este código.

As etapas de SE Suite e Salesforce ainda não estão mapeadas: cada uma levanta
NaoMapeado até a gente gravar os cliques de verdade (comando `gravar`).
"""
from __future__ import annotations

from pathlib import Path

PERFIL = Path.home() / ".sebrae-robo" / "perfil"

# Botão flutuante injetado em toda página. Só aparece quando o robô está
# esperando o "play" (login feito, ou confirmação antes de enviar algo).
_SCRIPT_BOTAO = r"""
(() => {
  if (window.top !== window) return;
  const montar = async () => {
    if (!window.roboEstado) return;
    const estado = await window.roboEstado();
    const velho = document.getElementById('__robo_play');
    if (velho) velho.remove();
    if (!estado || !estado.esperando) return;
    const caixa = document.createElement('div');
    caixa.id = '__robo_play';
    caixa.style.cssText = 'position:fixed;right:20px;bottom:20px;z-index:2147483647;' +
      'background:#111;color:#fff;font:14px system-ui,sans-serif;padding:14px 16px;' +
      'border-radius:10px;box-shadow:0 6px 24px rgba(0,0,0,.35);max-width:320px';
    const msg = document.createElement('div');
    msg.textContent = estado.mensagem;
    msg.style.marginBottom = '10px';
    const botao = document.createElement('button');
    botao.textContent = '▶ ' + (estado.botao || 'Continuar');
    botao.style.cssText = 'background:#22c55e;color:#000;border:0;border-radius:6px;' +
      'padding:8px 14px;font:600 14px system-ui,sans-serif;cursor:pointer';
    botao.onclick = async () => { botao.disabled = true; botao.textContent = 'Rodando…'; await window.roboPlay(); caixa.remove(); };
    caixa.append(msg, botao);
    document.documentElement.appendChild(caixa);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar);
  else montar();
})();
"""


class NaoMapeado(Exception):
    """Etapa que ainda precisa ser gravada com as telas reais."""


class Robo:
    def __init__(self, urls: dict[str, str], headless: bool = False):
        self.urls = urls
        self.headless = headless
        self._estado = {"esperando": False, "mensagem": "", "botao": ""}
        self._pw = self.ctx = None

    def __enter__(self) -> "Robo":
        from playwright.sync_api import sync_playwright

        PERFIL.mkdir(parents=True, exist_ok=True)
        self._pw = sync_playwright().start()
        opcoes = dict(headless=self.headless, viewport=None, accept_downloads=True)
        try:  # Usa o Google Chrome instalado no Mac/PC, se existir.
            self.ctx = self._pw.chromium.launch_persistent_context(str(PERFIL), channel="chrome", **opcoes)
        except Exception:
            self.ctx = self._pw.chromium.launch_persistent_context(str(PERFIL), **opcoes)
        self.ctx.expose_binding("roboEstado", lambda _src: dict(self._estado))
        self.ctx.expose_binding("roboPlay", lambda _src: self._estado.update(esperando=False))
        self.ctx.add_init_script(_SCRIPT_BOTAO)
        return self

    def __exit__(self, *exc):
        try:
            self.ctx.close()
        finally:
            self._pw.stop()

    def aba(self, nome: str):
        """Abre (ou reaproveita) a aba do sistema `nome`."""
        url = self.urls.get(nome) or "about:blank"
        for p in self.ctx.pages:
            if p.url.startswith(url) and url != "about:blank":
                return p
        livre = next((p for p in self.ctx.pages if p.url == "about:blank"), None)
        page = livre or self.ctx.new_page()
        if url != "about:blank":
            page.goto(url)
        return page

    def esperar_play(self, mensagem: str, botao: str = "Continuar", timeout_min: int = 30):
        """Mostra o botão ▶ em todas as abas e bloqueia até alguém clicar."""
        self._estado.update(esperando=True, mensagem=mensagem, botao=botao)
        for p in self.ctx.pages:
            try:
                p.evaluate(_SCRIPT_BOTAO)
            except Exception:
                pass
        print(f"\n⏸  {mensagem}\n   (clica no ▶ verde no canto da página)")
        esperou = 0
        while self._estado["esperando"]:
            pagina = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
            pagina.wait_for_timeout(400)  # bombeia os eventos do navegador
            esperou += 400
            if esperou > timeout_min * 60_000:
                raise TimeoutError("Ninguém apertou o ▶ a tempo.")
        print("▶  seguindo…")


# --------------------------------------------------------------------------
# Roteiros por sistema. Cada função recebe a aba já logada.
# Preencher depois de gravar as telas (python sebrae.py gravar <sistema>).
# --------------------------------------------------------------------------

def foco_registrar_interacao(page, contrato: dict, parcela: dict, destino: Path) -> Path:
    """FOCO (Salesforce): registra a interação da parcela e baixa o relatório de
    interação para `destino` (pasta 3-foco). Devolve o caminho do arquivo baixado."""
    raise NaoMapeado("FOCO (Salesforce): registrar a interação e baixar o relatório de interação")


def sesuite_enviar_relatorio(page, contrato: dict, parcela: dict, arquivos: list[Path]):
    raise NaoMapeado("SE Suite: abrir processo de pagamento e anexar relatório + FOCO")


def sesuite_inserir_nf(page, contrato: dict, parcela: dict, nf: Path):
    raise NaoMapeado("SE Suite: inserir a NF no processo aprovado")


def gravar(urls: dict[str, str], sistema: str):
    """Abre o navegador com o gravador do Playwright pra registrar os cliques."""
    with Robo(urls) as robo:
        page = robo.aba(sistema)
        print(
            "Abriu o navegador + a janela do gravador (Playwright Inspector).\n"
            "1. Loga normal.\n"
            "2. No Inspector, clica em 'Record' e faz o caminho completo uma vez.\n"
            "3. Copia o código que aparecer no Inspector e me manda.\n"
            "4. Fecha o Inspector (ou clica em Resume) pra terminar."
        )
        page.pause()
