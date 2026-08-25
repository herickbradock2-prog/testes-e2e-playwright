"""Interceptação de rede: testar o caminho de falha sem quebrar o servidor.

`page.route` põe o teste entre o navegador e a rede. Dá para responder um 500,
devolver um corpo diferente, atrasar, ou abortar a conexão — tudo sem tocar na
aplicação real.

Isso importa porque o caminho de erro é o menos exercitado à mão e o mais fácil
de quebrar sem ninguém notar. Sem interceptação, testar "o que a tela faz
quando a API cai" exigiria derrubar a API de verdade — inviável numa suíte.
"""

from playwright.sync_api import expect

from paginas.login import PaginaLogin
from paginas.tarefas import PaginaTarefas


def responder_com_erro(rota, *_ignorado) -> None:
    """Handler de rota que finge uma falha do servidor.

    O `*_ignorado` não é enfeite. O Playwright inspeciona a assinatura do
    handler: se ela aceita dois argumentos, ele chama `handler(route, request)`.
    Um segundo parâmetro com valor padrão — `def handler(rota, status=500)` —
    conta como "aceita dois", e o `Request` chega no lugar do padrão. O sintoma
    é um `TypeError: Object of type Request is not JSON serializable` vindo lá
    de dentro do `fulfill`, longe da linha que causou o problema.
    """
    rota.fulfill(
        status=500,
        content_type="application/json; charset=utf-8",
        body='{"erro": "indisponível"}',
    )


def test_falha_ao_carregar_tarefas_mostra_o_aviso_e_nao_a_lista(
    pagina, pagina_login: PaginaLogin
):
    # A rota precisa existir ANTES da requisição acontecer — por isso este
    # teste parte do login, e não da fixture `painel` (que já carregou tudo).
    pagina.route("**/api/tarefas*", responder_com_erro)

    tarefas = pagina_login.entrar()

    expect(tarefas.aviso_de_falha()).to_be_visible()
    expect(tarefas.indicador_de_carregamento()).to_be_hidden()
    expect(tarefas.campo_nova_tarefa()).to_be_hidden()


def test_tentar_novamente_se_recupera_depois_que_a_api_volta(
    pagina, pagina_login: PaginaLogin
):
    """O caminho completo: cai, avisa, e volta quando a rede volta."""
    pagina.route("**/api/tarefas*", responder_com_erro)
    tarefas = pagina_login.entrar()
    expect(tarefas.aviso_de_falha()).to_be_visible()

    # Devolve a rota ao servidor de verdade e tenta de novo.
    pagina.unroute("**/api/tarefas*")
    tarefas.botao_tentar_novamente().click()

    expect(tarefas.caixa_da_tarefa("Revisar o relatório trimestral")).to_be_visible()
    expect(tarefas.aviso_de_falha()).to_be_hidden()


def test_uma_resposta_manipulada_muda_a_lista_sem_mexer_no_servidor(
    pagina, pagina_login: PaginaLogin
):
    """A interceptação também serve para *fabricar* estado difícil de obter."""
    pagina.route(
        "**/api/tarefas*",
        lambda rota: rota.fulfill(
            status=200,
            content_type="application/json; charset=utf-8",
            body='{"tarefas": [{"id": 9, "titulo": "Semente falsa", "concluida": false}]}',
        ),
    )

    tarefas = pagina_login.entrar()

    expect(tarefas.caixa_da_tarefa("Semente falsa")).to_be_visible()
    expect(tarefas.itens()).to_have_count(1)
    expect(tarefas.resumo()).to_have_text("1 pendente de 1")


def test_falha_no_envio_do_contato_mostra_alerta(pagina, painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    pagina.route("**/api/contato", responder_com_erro)

    contato.preencher_valido().enviar()

    expect(contato.falha_de_envio()).to_be_visible()
    expect(contato.confirmacao()).to_be_hidden()
    # O que o usuário digitou continua lá — perder o texto numa falha de rede
    # seria um bug, e este teste o pegaria.
    expect(contato.campo("mensagem")).not_to_have_value("")


def test_a_conexao_abortada_e_tratada_como_falha(pagina, painel: PaginaTarefas):
    """Não é só status 500: uma conexão que morre também precisa ser tratada."""
    registros = painel.ir_para_registros()
    expect(registros.linhas()).to_have_count(5)

    pagina.route("**/api/registros*", lambda rota: rota.abort())
    registros.proxima_pagina()

    expect(registros.aviso_de_falha()).to_be_visible()
    expect(registros.linhas()).to_have_count(0)
