"""Fluxo de autenticação.

Nenhum teste deste arquivo conhece um seletor. Todos falam com a página pelo
Page Object, que por sua vez fala por papel e nome acessível.
"""

from playwright.sync_api import expect

from paginas.login import PaginaLogin


def test_a_tela_de_login_abre_com_o_titulo_certo(pagina_login: PaginaLogin):
    expect(pagina_login.titulo()).to_be_visible()
    assert pagina_login.titulo_do_documento() == "Tarefas — aplicação de exemplo"


def test_login_com_credenciais_validas_abre_o_painel(pagina_login: PaginaLogin):
    tarefas = pagina_login.entrar("ana", "senha123")

    # `to_be_visible` espera o painel aparecer. O clique volta antes de a
    # requisição de login terminar, então perguntar `is_visible()` aqui daria
    # False — e um teste escrito assim falharia de forma intermitente.
    expect(tarefas.nome_do_usuario_logado()).to_contain_text("Ana Ribeiro")
    expect(pagina_login.titulo()).to_be_hidden()


def test_senha_incorreta_mostra_alerta_e_nao_entra(pagina_login: PaginaLogin):
    pagina_login.entrar("ana", "senha-errada")

    expect(pagina_login.mensagem_de_erro()).to_have_text("Usuário ou senha inválidos.")
    expect(pagina_login.titulo()).to_be_visible()


def test_campos_vazios_sao_barrados_antes_de_chamar_o_servidor(pagina_login: PaginaLogin):
    pagina_login.entrar("", "")

    expect(pagina_login.mensagem_de_erro()).to_have_text("Preencha usuário e senha.")


def test_sair_volta_ao_login_e_limpa_a_sessao(painel, pagina):
    painel.sair()

    expect(pagina.get_by_role("heading", name="Entrar no Tarefas")).to_be_visible()
    # A sessão some de verdade, não só da tela.
    assert pagina.evaluate("() => localStorage.getItem('e2e.sessao')") is None
