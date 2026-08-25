"""Captura de evidência quando um teste falha.

Um E2E que falha só com "expected 4, got 3" custa caro: alguém precisa
reproduzir a falha à mão para descobrir o que a tela mostrava. Guardar um
screenshot e o HTML no momento exato da falha transforma essa investigação em
abrir dois arquivos.

A fixture `pagina` (em `tests/conftest.py`) faz isso sozinha, no teardown,
consultando o relatório que o gancho `pytest_runtest_makereport` pendurou no
item do teste.
"""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas


@pytest.mark.xfail(strict=True, reason="falha proposital: demonstra a captura de evidência")
def test_falha_de_proposito_para_gerar_evidencia(painel: PaginaTarefas):
    """Este teste PRECISA falhar.

    `strict=True` faz com que ele também quebre a suíte se um dia passar — o
    que significaria que a demonstração parou de demonstrar. Ao falhar, a
    fixture `pagina` salva `capturas/<carimbo>_<worker>_<teste>.png` e `.html`
    antes de fechar a aba.
    """
    painel.adicionar("Uma tarefa qualquer")

    expect(painel.itens()).to_have_count(99)


def test_a_captura_salva_screenshot_e_html_da_pagina(
    painel: PaginaTarefas, pagina, capturar_evidencia, tmp_path
):
    """Verifica o próprio mecanismo de captura, sem depender de ordem de teste.

    Chama a mesma função que o teardown chamaria e confere o que saiu: um PNG
    com bytes de imagem de verdade e um HTML que contém o estado da tela no
    momento — inclusive a tarefa recém-criada.
    """
    painel.adicionar("Tarefa que deve aparecer na evidência")
    expect(painel.caixa_da_tarefa("Tarefa que deve aparecer na evidência")).to_be_visible()

    caminhos = capturar_evidencia(pagina, "verificacao_do_mecanismo")

    imagem = caminhos["screenshot"]
    html = caminhos["html"]
    assert imagem.exists() and html.exists()

    # PNG de verdade começa com esta assinatura de 8 bytes.
    assert imagem.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert imagem.stat().st_size > 1000

    conteudo = html.read_text(encoding="utf-8")
    assert "Tarefa que deve aparecer na evidência" in conteudo
    assert "Minhas tarefas" in conteudo

    # Limpa o que este teste criou; o teste propositalmente falho continua
    # deixando a sua evidência em `capturas/`.
    imagem.unlink()
    html.unlink()


def test_o_diretorio_de_capturas_e_criado_sob_demanda(capturar_evidencia, pagina):
    """A pasta não precisa existir no repositório — ela nasce quando é usada."""
    pagina.goto("/")
    caminhos = capturar_evidencia(pagina, "criacao_do_diretorio")

    diretorio = Path(caminhos["screenshot"]).parent
    assert diretorio.is_dir()
    assert diretorio.name == "capturas"

    for caminho in caminhos.values():
        caminho.unlink()
