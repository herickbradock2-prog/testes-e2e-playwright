"""Operação pelo teclado.

Um fluxo que só funciona com mouse está quebrado para quem usa leitor de tela,
para quem navega por teclado por preferência, e para quem tem uma lesão que
impede usar o mouse. Estes testes percorrem o caminho principal usando apenas
Tab, Enter e as setas — sem um único clique.

O efeito colateral é que eles também verificam a ordem de foco: se alguém
inserir um `<div tabindex="0">` decorativo no meio do formulário, a contagem de
Tabs muda e o teste avisa.
"""

from playwright.sync_api import Page, expect

from paginas.login import PaginaLogin
from paginas.tarefas import PaginaTarefas

LIMITE_DE_TABS = 15


def tabular_ate(pagina: Page, id_alvo: str) -> list[str]:
    """Pressiona Tab até o elemento de id `id_alvo` receber o foco.

    Devolve a trilha de ids percorrida, para que a falha diga *onde* o foco
    parou em vez de só "não chegou".
    """
    trilha: list[str] = []
    for _ in range(LIMITE_DE_TABS):
        pagina.keyboard.press("Tab")
        atual = pagina.evaluate("() => document.activeElement.id || '(sem id)'")
        trilha.append(atual)
        if atual == id_alvo:
            return trilha
    raise AssertionError(
        f"o foco nunca chegou em {id_alvo!r} em {LIMITE_DE_TABS} Tabs; trilha: {trilha}"
    )


def test_e_possivel_entrar_usando_somente_o_teclado(pagina, pagina_login: PaginaLogin):
    trilha = tabular_ate(pagina, "usuario")
    assert trilha == ["usuario"], f"o campo de usuário não é o primeiro foco: {trilha}"

    pagina.keyboard.type("ana")
    pagina.keyboard.press("Tab")
    assert pagina.evaluate("() => document.activeElement.id") == "senha"
    pagina.keyboard.type("senha123")

    # Enter num campo de texto envia o formulário — comportamento nativo que só
    # existe porque o formulário é um `<form>` com um botão `type="submit"`.
    pagina.keyboard.press("Enter")

    tarefas = PaginaTarefas(pagina)
    expect(tarefas.nome_do_usuario_logado()).to_contain_text("Ana Ribeiro")


def test_o_botao_entrar_vem_logo_depois_da_senha_na_ordem_de_foco(pagina, pagina_login):
    # `fill` deixa o foco no último campo preenchido, então partimos de "senha".
    pagina_login.preencher("ana", "senha123")
    assert pagina.evaluate("() => document.activeElement.id") == "senha"

    pagina.keyboard.press("Tab")

    focado = pagina.evaluate("() => document.activeElement.textContent")
    assert focado == "Entrar", f"depois da senha o foco caiu em {focado!r}"

    # Enter num botão focado o aciona — de novo, comportamento nativo.
    pagina.keyboard.press("Enter")
    expect(PaginaTarefas(pagina).nome_do_usuario_logado()).to_contain_text("Ana Ribeiro")


def test_e_possivel_adicionar_uma_tarefa_somente_com_o_teclado(
    pagina, painel: PaginaTarefas
):
    tabular_ate(pagina, "nova-tarefa")

    pagina.keyboard.type("Tarefa digitada sem mouse")
    pagina.keyboard.press("Enter")

    expect(painel.caixa_da_tarefa("Tarefa digitada sem mouse")).to_be_visible()
    expect(painel.itens()).to_have_count(4)


def test_e_possivel_concluir_uma_tarefa_com_espaco(pagina, painel: PaginaTarefas):
    caixa = painel.caixa_da_tarefa("Revisar o relatório trimestral")
    caixa.focus()

    # Espaço é o acionamento nativo de um checkbox — e funciona porque o
    # controle é um `<input type="checkbox">` de verdade, não uma div estilizada.
    pagina.keyboard.press(" ")

    expect(caixa).to_be_checked()
    expect(painel.resumo()).to_have_text("1 pendente de 3")


def test_as_abas_respondem_as_setas_do_teclado(pagina, painel: PaginaTarefas):
    painel.aba("Tarefas").focus()

    pagina.keyboard.press("ArrowRight")

    expect(painel.aba("Contato")).to_have_attribute("aria-selected", "true")
    expect(pagina.get_by_role("heading", name="Fale com a equipe")).to_be_visible()

    pagina.keyboard.press("ArrowLeft")

    expect(painel.aba("Tarefas")).to_have_attribute("aria-selected", "true")


def test_todo_controle_do_painel_tem_nome_acessivel(painel: PaginaTarefas, pagina):
    """Nenhum botão ou campo pode ser anônimo.

    Se este teste falhar, um leitor de tela anunciaria "botão" sem dizer qual —
    e, não por acaso, nenhum seletor por papel conseguiria encontrá-lo.
    """
    anonimos = pagina.evaluate(
        """() => {
            const nome = (el) =>
                (el.getAttribute('aria-label') ||
                 (el.labels && el.labels[0] && el.labels[0].textContent) ||
                 el.textContent || '').trim();
            return Array.from(
                document.querySelectorAll('button, input, textarea, select')
            )
                .filter((el) => el.offsetParent !== null)
                .filter((el) => nome(el) === '')
                .map((el) => el.outerHTML.slice(0, 120));
        }"""
    )
    assert anonimos == [], f"controles sem nome acessível: {anonimos}"
