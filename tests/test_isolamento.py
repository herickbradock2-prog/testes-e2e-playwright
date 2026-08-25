"""Isolamento entre testes.

O par `test_isolamento_parte_um` / `test_isolamento_parte_dois` existe para
falhar caso o isolamento se perca. Ambos criam a *mesma* tarefa e afirmam que
ela existe exatamente uma vez. Se os dois compartilhassem o `localStorage` —
por exemplo se o contexto do navegador virasse `scope="session"` para
"economizar tempo" — o segundo a rodar encontraria duas e falharia.

É um alarme, não um enfeite: ele dispara justamente quando alguém mexer no
escopo das fixtures sem perceber o que está trocando.
"""

from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas

TAREFA_DISPUTADA = "Tarefa que só pode existir uma vez"


def test_isolamento_parte_um(painel: PaginaTarefas):
    painel.adicionar(TAREFA_DISPUTADA)

    expect(painel.caixa_da_tarefa(TAREFA_DISPUTADA)).to_have_count(1)
    expect(painel.itens()).to_have_count(4)


def test_isolamento_parte_dois(painel: PaginaTarefas):
    painel.adicionar(TAREFA_DISPUTADA)

    expect(painel.caixa_da_tarefa(TAREFA_DISPUTADA)).to_have_count(1)
    expect(painel.itens()).to_have_count(4)


def test_sujar_o_armazenamento_de_proposito(painel: PaginaTarefas, pagina):
    """Deixa lixo para trás — de propósito.

    Este teste é a primeira metade de uma prova em dois atos. Ele grava uma
    chave inconfundível no `localStorage` e adiciona uma tarefa extra. O teste
    seguinte verifica que nada disso sobreviveu.
    """
    pagina.evaluate("() => localStorage.setItem('lixo.deste.teste', 'x')")
    painel.adicionar("Sujeira deliberada")

    assert "lixo.deste.teste" in pagina.evaluate("() => Object.keys(localStorage)")
    expect(painel.itens()).to_have_count(4)


def test_o_contexto_seguinte_comeca_sem_nada_no_armazenamento(pagina):
    """A segunda metade: o lixo do teste anterior não chegou aqui.

    Um contexto novo é um usuário novo. Nenhuma linha de limpeza foi escrita
    para que isto fosse verdade — o descarte do contexto no teardown basta.
    """
    pagina.goto("/")

    chaves = pagina.evaluate("() => Object.keys(localStorage)")
    assert chaves == [], f"o contexto trouxe estado de outro teste: {chaves}"
    assert pagina.context.cookies() == []
