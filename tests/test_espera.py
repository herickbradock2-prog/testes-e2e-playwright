"""Espera automática — o assunto central de qualquer suíte E2E confiável.

A aplicação tem um atraso artificial e configurável no carregamento das
tarefas. Estes testes usam esse atraso para mostrar, com números medidos, que
a espera do Playwright resolve o estado de carregamento sozinha.

Não há `time.sleep` em lugar nenhum desta suíte. O único `time` importado aqui
serve para *medir* o que aconteceu, nunca para pausar a execução.
"""

import time

from playwright.sync_api import expect

from paginas.login import PaginaLogin

ATRASO_LONGO_MS = 2000
PRIMEIRA_TAREFA = "Revisar o relatório trimestral"


def test_o_indicador_de_carregamento_aparece_e_depois_some(pagina_login: PaginaLogin):
    tarefas = pagina_login.abrir(atraso_ms=ATRASO_LONGO_MS).entrar()

    expect(tarefas.indicador_de_carregamento()).to_be_visible()
    expect(tarefas.indicador_de_carregamento()).to_have_text("Carregando tarefas…")

    # Esta única linha absorve os 2 segundos de atraso. Sem sleep, sem retry
    # escrito à mão, sem número mágico.
    expect(tarefas.caixa_da_tarefa(PRIMEIRA_TAREFA)).to_be_visible()
    expect(tarefas.indicador_de_carregamento()).to_be_hidden()


def test_a_espera_automatica_cobre_um_atraso_que_um_sleep_curto_perderia(
    pagina_login: PaginaLogin,
):
    """O teste que justifica a regra "nunca durma um tempo fixo".

    Logo depois do clique, a tarefa ainda não existe: um `time.sleep(0.2)`
    seguido de uma asserção teria falhado aqui. A asserção do Playwright, em
    vez de olhar uma vez, olha de novo até o prazo — e passa.
    """
    inicio = time.monotonic()
    tarefas = pagina_login.abrir(atraso_ms=ATRASO_LONGO_MS).entrar()

    # Instantâneo: o DOM ainda não tem a tarefa. É exatamente o momento em que
    # um teste baseado em pausa fixa curta olharia — e concluiria errado.
    assert tarefas.caixa_da_tarefa(PRIMEIRA_TAREFA).count() == 0

    expect(tarefas.caixa_da_tarefa(PRIMEIRA_TAREFA)).to_be_visible()
    decorrido = time.monotonic() - inicio

    # Esperamos de fato pelo atraso do servidor…
    assert decorrido >= ATRASO_LONGO_MS / 1000 * 0.75, (
        f"esperou só {decorrido:.2f}s; o atraso do servidor era "
        f"{ATRASO_LONGO_MS / 1000:.2f}s"
    )
    # …e não pelo teto do timeout. A espera termina quando o fato acontece.
    assert decorrido < 10.0


def test_a_assercao_reavalia_ate_a_condicao_virar_verdadeira(painel, pagina):
    """Prova direta de que `expect` reavalia, em vez de olhar uma vez só.

    Agendamos uma mudança no DOM para daqui a 700ms e afirmamos o resultado
    *antes* de ela acontecer. `to_have_text` só pode passar se estiver
    consultando a página repetidamente.
    """
    pagina.evaluate(
        """() => {
            setTimeout(() => {
                document.getElementById('contador').textContent = 'sincronizado';
            }, 700);
        }"""
    )
    inicio = time.monotonic()

    expect(painel.resumo()).to_have_text("sincronizado")

    decorrido = time.monotonic() - inicio
    assert decorrido >= 0.5, f"passou rápido demais ({decorrido:.2f}s) para ter esperado"


def test_uma_acao_espera_o_elemento_ficar_acionavel(pagina_login: PaginaLogin):
    """`click` também espera — não só as asserções.

    O botão "Adicionar" só existe depois que as tarefas carregam. Clicar nele
    imediatamente após o login funciona porque o Playwright espera o elemento
    existir, ficar visível, estável e habilitado antes de mandar o evento.
    """
    tarefas = pagina_login.abrir(atraso_ms=1500).entrar()

    tarefas.campo_nova_tarefa().fill("Escrita durante o carregamento")
    tarefas.botao_adicionar().click()

    expect(tarefas.caixa_da_tarefa("Escrita durante o carregamento")).to_be_visible()
