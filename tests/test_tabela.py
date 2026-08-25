"""Tabela paginada de registros.

Uma tabela HTML correta já vem com papéis prontos: `table`, `rowgroup`, `row`,
`columnheader`, `cell`. Aproveitá-los é mais barato que inventar `data-testid`
para cada célula — e vale de graça como verificação de que a semântica da
tabela está certa.
"""

from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas


def test_a_tabela_expoe_os_cabecalhos_de_coluna(painel: PaginaTarefas):
    registros = painel.ir_para_registros()

    expect(registros.tabela()).to_be_visible()
    expect(registros.cabecalhos()).to_have_text(["ID", "Cliente", "Cidade", "Valor"])


def test_a_primeira_pagina_traz_cinco_registros(painel: PaginaTarefas):
    registros = painel.ir_para_registros()

    expect(registros.linhas()).to_have_count(5)
    expect(registros.indicador_de_pagina()).to_have_text("Página 1 de 4")
    assert registros.clientes_visiveis()[0] == "Padaria Aurora"


def test_as_celulas_da_primeira_linha_tem_os_valores_esperados(painel: PaginaTarefas):
    registros = painel.ir_para_registros()

    expect(registros.celulas_da_linha(0)).to_have_text(
        ["100", "Padaria Aurora", "Belo Horizonte", "R$ 120,50"]
    )


def test_anterior_comeca_desabilitado_na_primeira_pagina(painel: PaginaTarefas):
    registros = painel.ir_para_registros()

    expect(registros.botao_anterior()).to_be_disabled()
    expect(registros.botao_proxima()).to_be_enabled()


def test_avancar_troca_o_conteudo_da_pagina(painel: PaginaTarefas):
    registros = painel.ir_para_registros()
    primeiros = registros.clientes_visiveis()

    registros.proxima_pagina()

    expect(registros.indicador_de_pagina()).to_have_text("Página 2 de 4")
    assert registros.clientes_visiveis()[0] == "Café Palmeira"
    assert registros.clientes_visiveis() != primeiros
    expect(registros.botao_anterior()).to_be_enabled()


def test_voltar_devolve_a_pagina_anterior(painel: PaginaTarefas):
    registros = painel.ir_para_registros()
    registros.proxima_pagina()
    expect(registros.indicador_de_pagina()).to_have_text("Página 2 de 4")

    registros.pagina_anterior()

    expect(registros.indicador_de_pagina()).to_have_text("Página 1 de 4")
    assert registros.clientes_visiveis()[0] == "Padaria Aurora"


def test_a_ultima_pagina_tem_o_resto_e_desabilita_proxima(painel: PaginaTarefas):
    registros = painel.ir_para_registros()

    # Uma asserção entre os cliques. Avançar três páginas são três transições
    # assíncronas, e o teste espera cada uma antes de provocar a seguinte —
    # em vez de disparar tudo e torcer.
    for numero in (2, 3, 4):
        registros.proxima_pagina()
        expect(registros.indicador_de_pagina()).to_have_text(f"Página {numero} de 4")
    # 18 registros, 5 por página → a última tem 3.
    expect(registros.linhas()).to_have_count(3)
    expect(registros.botao_proxima()).to_be_disabled()
    assert registros.clientes_visiveis() == [
        "Tinturaria Clara",
        "Serralheria Pico",
        "Confeitaria Aurora",
    ]


def test_tres_cliques_seguidos_avancam_tres_paginas(painel: PaginaTarefas):
    """Regressão de uma corrida real, encontrada por esta suíte.

    A primeira versão da aplicação calculava a próxima página a partir de uma
    variável que só era atualizada quando a resposta chegava. Três cliques
    rápidos em "Próxima" liam o valor antigo e pediam a mesma página duas
    vezes: o usuário clicava três vezes e avançava duas.

    A correção foi travar os botões enquanto a requisição está no ar. Isso
    conserta a aplicação para quem clica rápido e, de brinde, deixa o teste
    determinístico: `click` espera o botão voltar a ficar acionável, então os
    três cliques se serializam sem nenhuma espera escrita à mão.
    """
    registros = painel.ir_para_registros()

    registros.proxima_pagina()
    registros.proxima_pagina()
    registros.proxima_pagina()

    expect(registros.indicador_de_pagina()).to_have_text("Página 4 de 4")
    expect(registros.linhas()).to_have_count(3)
