"""Lista de tarefas: adicionar, concluir, reabrir e remover."""

from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas

SEMENTE = [
    "Revisar o relatório trimestral",
    "Responder o e-mail do fornecedor",
    "Agendar a reunião de equipe",
]


def test_a_lista_comeca_com_as_tarefas_semeadas(painel: PaginaTarefas):
    expect(painel.itens()).to_have_count(3)
    assert painel.titulos_visiveis() == SEMENTE


def test_o_resumo_conta_as_pendentes(painel: PaginaTarefas):
    # Duas pendentes de três: a terceira já vem concluída da semente.
    expect(painel.resumo()).to_have_text("2 pendentes de 3")


def test_adicionar_uma_tarefa_a_coloca_no_fim_da_lista(painel: PaginaTarefas):
    painel.adicionar("Comprar café para o escritório")

    expect(painel.caixa_da_tarefa("Comprar café para o escritório")).to_be_visible()
    expect(painel.itens()).to_have_count(4)
    assert painel.titulos_visiveis()[-1] == "Comprar café para o escritório"
    expect(painel.resumo()).to_have_text("3 pendentes de 4")


def test_o_campo_e_limpo_depois_de_adicionar(painel: PaginaTarefas):
    painel.adicionar("Levar o cachorro ao veterinário")

    expect(painel.campo_nova_tarefa()).to_have_value("")


def test_adicionar_varias_tarefas_preserva_a_ordem(painel: PaginaTarefas):
    novas = ["Primeira nova", "Segunda nova", "Terceira nova"]
    for titulo in novas:
        painel.adicionar(titulo)

    expect(painel.itens()).to_have_count(6)
    assert painel.titulos_visiveis() == SEMENTE + novas


def test_uma_tarefa_em_branco_e_recusada_com_alerta(painel: PaginaTarefas):
    painel.adicionar("    ")

    expect(painel.erro_de_tarefa()).to_be_visible()
    expect(painel.itens()).to_have_count(3)


def test_concluir_marca_a_caixa_e_atualiza_o_resumo(painel: PaginaTarefas):
    painel.concluir("Revisar o relatório trimestral")

    expect(painel.caixa_da_tarefa("Revisar o relatório trimestral")).to_be_checked()
    expect(painel.resumo()).to_have_text("1 pendente de 3")


def test_reabrir_uma_tarefa_desfaz_a_conclusao(painel: PaginaTarefas):
    painel.reabrir("Agendar a reunião de equipe")

    expect(painel.caixa_da_tarefa("Agendar a reunião de equipe")).not_to_be_checked()
    expect(painel.resumo()).to_have_text("3 pendentes de 3")


def test_remover_tira_a_tarefa_da_lista(painel: PaginaTarefas):
    painel.remover("Responder o e-mail do fornecedor")

    expect(painel.caixa_da_tarefa("Responder o e-mail do fornecedor")).to_have_count(0)
    expect(painel.itens()).to_have_count(2)
    # Sobrou uma pendente e uma concluída — o resumo conta o total restante.
    expect(painel.resumo()).to_have_text("1 pendente de 2")


def test_remover_todas_mostra_o_aviso_de_lista_vazia(painel: PaginaTarefas):
    for titulo in SEMENTE:
        painel.remover(titulo)

    expect(painel.itens()).to_have_count(0)
    expect(painel.aviso_de_lista_vazia()).to_be_visible()
    expect(painel.resumo()).to_have_text("0 pendentes de 0")
