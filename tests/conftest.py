"""Fixtures da suíte.

O escopo de cada fixture aqui não é decoração — é o que decide se a suíte é
rápida, se é isolada, e se pode rodar em paralelo.

    servidor    sessão   subir um HTTP server por teste seria puro desperdício
    playwright  sessão   idem para o driver
    navegador   sessão   lançar Chromium custa ~200ms; fazer isso 36 vezes, não
    contexto    teste    AQUI está o isolamento: cookies, localStorage e cache
                         novos a cada teste, de graça, sem precisar limpar nada
    pagina      teste    uma aba nova por teste, e a captura de evidência

A linha que separa "sessão" de "teste" é a linha entre *caro e imutável* e
*estado do usuário*. Tudo que guarda estado do usuário vive no contexto, e o
contexto morre no fim de cada teste.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    expect,
    sync_playwright,
)

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.servidor import ServidorApp  # noqa: E402
from paginas.login import PaginaLogin  # noqa: E402
from paginas.tarefas import PaginaTarefas  # noqa: E402

DIRETORIO_CAPTURAS = RAIZ / "capturas"

#: Timeout padrão das ações e das asserções `expect`. Generoso o bastante para
#: absorver uma máquina lenta, curto o bastante para uma falha real doer rápido.
#:
#: Este número é o *teto* da espera, não a sua duração. Uma asserção que passa
#: em 30ms custa 30ms; o teto só é gasto quando algo está de fato quebrado.
TIMEOUT_MS = 10_000

# `expect` tem um timeout próprio (5s por padrão), independente do timeout de
# ações do contexto. Alinhar os dois evita a surpresa de uma ação esperar 10s e
# a asserção logo abaixo desistir aos 5s.
expect.set_options(timeout=TIMEOUT_MS)


# --------------------------------------------------------------------- infra
def identificador_do_worker() -> str:
    """Identifica o processo quando a suíte roda em paralelo com pytest-xdist.

    Sem isso, dois workers que falham ao mesmo tempo escreveriam no mesmo
    arquivo de evidência e um sobrescreveria o outro.
    """
    return os.environ.get("PYTEST_XDIST_WORKER", "principal")


def salvar_evidencia(pagina: Page, nome_do_teste: str) -> dict[str, Path]:
    """Guarda screenshot e HTML da página, e devolve os caminhos.

    Chamado automaticamente quando um teste falha (ver a fixture `pagina`), e
    disponível para os testes através da fixture `capturar_evidencia`.
    """
    DIRETORIO_CAPTURAS.mkdir(parents=True, exist_ok=True)
    seguro = "".join(c if c.isalnum() or c in "-_" else "_" for c in nome_do_teste)[:80]
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = DIRETORIO_CAPTURAS / f"{carimbo}_{identificador_do_worker()}_{seguro}"

    caminhos: dict[str, Path] = {}
    try:
        imagem = base.with_suffix(".png")
        pagina.screenshot(path=str(imagem), full_page=True)
        caminhos["screenshot"] = imagem
    except Exception as erro:  # a página pode já ter fechado ou travado
        print(f"[evidência] screenshot falhou: {erro}")

    try:
        html = base.with_suffix(".html")
        html.write_text(pagina.content(), encoding="utf-8")
        caminhos["html"] = html
    except Exception as erro:
        print(f"[evidência] HTML falhou: {erro}")

    if caminhos:
        print("\n[evidência] " + "  ".join(str(c) for c in caminhos.values()))
    return caminhos


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Pendura o relatório de cada fase no item do teste.

    Fixtures rodam o teardown *depois* do relatório da fase `call` existir, mas
    não recebem esse relatório. Este gancho é a ponte: guarda o relatório em
    `item.relatorio_call` para que a fixture `pagina` possa perguntar, no
    teardown, "este teste falhou?".
    """
    saida = yield
    relatorio = saida.get_result()
    setattr(item, f"relatorio_{relatorio.when}", relatorio)


def _o_teste_falhou(item) -> bool:
    """True para falhas reais e também para `xfail`.

    Um `xfail` é registrado com outcome "skipped" e o atributo `wasxfail`, e
    não como "failed". Sem tratar esse caso, o teste propositalmente falho
    desta suíte não produziria evidência nenhuma — que é justamente o que ele
    existe para demonstrar.
    """
    relatorio = getattr(item, "relatorio_call", None)
    if relatorio is None:
        relatorio = getattr(item, "relatorio_setup", None)
    if relatorio is None:
        return False
    return bool(relatorio.failed) or hasattr(relatorio, "wasxfail")


# ------------------------------------------------------------ escopo: sessão
@pytest.fixture(scope="session")
def servidor():
    """Sobe a aplicação de exemplo uma vez por sessão (por worker).

    Porta 0 = o sistema escolhe uma porta livre. É o que permite `-n auto` sem
    dois workers disputarem a mesma porta.
    """
    instancia = ServidorApp(porta=0)
    instancia.iniciar()
    yield instancia
    instancia.parar()


@pytest.fixture(scope="session")
def driver_playwright() -> Playwright:
    driver = sync_playwright().start()
    yield driver
    driver.stop()


@pytest.fixture(scope="session")
def navegador(driver_playwright: Playwright) -> Browser:
    """Um Chromium por sessão.

    Não há `playwright install` aqui: o ambiente já traz o navegador, apontado
    por PLAYWRIGHT_BROWSERS_PATH. Quem clonar o repositório roda
    `playwright install chromium` uma vez.
    """
    instancia = driver_playwright.chromium.launch(
        headless=os.environ.get("E2E_HEADED", "") != "1",
        slow_mo=int(os.environ.get("E2E_SLOW_MO", "0")),
    )
    yield instancia
    instancia.close()


# ------------------------------------------------------------- escopo: teste
@pytest.fixture
def contexto(navegador: Browser, servidor) -> BrowserContext:
    """Um contexto de navegador novo por teste — o isolamento mora aqui.

    Um contexto é um perfil de navegador limpo: sem cookies, sem
    `localStorage`, sem cache, sem service workers. Como a aplicação guarda
    sessão e tarefas no `localStorage`, "contexto novo" e "usuário novo" são a
    mesma coisa. Nenhum teste precisa limpar nada no fim — e por isso nenhum
    teste pode *esquecer* de limpar.
    """
    instancia = navegador.new_context(
        base_url=servidor.url,
        viewport={"width": 1280, "height": 900},
        locale="pt-BR",
    )
    instancia.set_default_timeout(TIMEOUT_MS)
    yield instancia
    instancia.close()


@pytest.fixture
def pagina(contexto: BrowserContext, request) -> Page:
    """Uma aba nova por teste, com captura de evidência no teardown."""
    aba = contexto.new_page()
    yield aba
    if _o_teste_falhou(request.node):
        salvar_evidencia(aba, request.node.name)
    aba.close()


@pytest.fixture
def erros_de_javascript(pagina: Page) -> list[str]:
    """Coleta exceções não tratadas da página.

    Uma lista vazia no fim do teste é uma afirmação forte: o fluxo não só
    produziu a tela certa, como produziu sem quebrar nada pelo caminho.
    """
    coletados: list[str] = []
    pagina.on("pageerror", lambda erro: coletados.append(str(erro)))
    return coletados


# -------------------------------------------------- fixtures de conveniência
@pytest.fixture
def pagina_login(pagina: Page) -> PaginaLogin:
    """A aplicação aberta na tela de login."""
    return PaginaLogin(pagina).abrir()


@pytest.fixture
def painel(pagina_login: PaginaLogin) -> PaginaTarefas:
    """Já autenticado, com a lista de tarefas carregada.

    A espera abaixo é o padrão que a suíte inteira segue: em vez de dormir um
    tempo arbitrário depois do login, esperamos por um *fato observável* — a
    primeira tarefa aparecer. Se o servidor estiver lento hoje, a espera
    simplesmente dura mais; ela não falha por isso.
    """
    tarefas = pagina_login.entrar()
    tarefas.caixa_da_tarefa("Revisar o relatório trimestral").wait_for(state="visible")
    return tarefas


@pytest.fixture
def capturar_evidencia():
    """Expõe `salvar_evidencia` para o teste que verifica a própria captura."""
    return salvar_evidencia
