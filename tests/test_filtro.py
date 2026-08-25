"""Filtro Todas / Pendentes / Concluídas.

Os botões de filtro são `aria-pressed`, então o estado "este filtro está
ativo" pode ser afirmado pelo mesmo atributo que um leitor de tela anuncia:
`get_by_role("button", name="Pendentes", pressed=True)`.
"""

from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas


def test_o_filtro_todas_vem_ativo_por_padrao(painel: PaginaTarefas):
    expect(painel.botao_de_filtro("todas")).to_have_attribute("aria-pressed", "true")
    expect(painel.botao_de_filtro("pendentes")).to_have_attribute("aria-pressed", "false")
    expect(painel.itens()).to_have_count(3)


def test_filtrar_por_pendentes_esconde_as_concluidas(painel: PaginaTarefas):
    painel.filtrar("pendentes")

    expect(painel.itens()).to_have_count(2)
    assert "Agendar a reunião de equipe" not in painel.titulos_visiveis()
    # O mesmo estado, afirmado pelo papel — sem tocar no atributo.
    expect(
        painel.pagina.get_by_role("button", name="Pendentes", exact=True, pressed=True)
    ).to_be_visible()


def test_filtrar_por_concluidas_mostra_so_o_que_foi_concluido(painel: PaginaTarefas):
    painel.concluir("Revisar o relatório trimestral")
    painel.filtrar("concluidas")

    assert painel.titulos_visiveis() == [
        "Revisar o relatório trimestral",
        "Agendar a reunião de equipe",
    ]


def test_voltar_para_todas_traz_a_lista_inteira_de_volta(painel: PaginaTarefas):
    painel.filtrar("concluidas")
    expect(painel.itens()).to_have_count(1)

    painel.filtrar("todas")
    expect(painel.itens()).to_have_count(3)


def test_um_filtro_sem_resultados_mostra_o_aviso(painel: PaginaTarefas):
    painel.concluir("Revisar o relatório trimestral")
    painel.concluir("Responder o e-mail do fornecedor")
    painel.filtrar("pendentes")

    expect(painel.itens()).to_have_count(0)
    expect(painel.aviso_de_lista_vazia()).to_be_visible()
    # O resumo conta o total real, não o que o filtro está mostrando.
    expect(painel.resumo()).to_have_text("0 pendentes de 3")
