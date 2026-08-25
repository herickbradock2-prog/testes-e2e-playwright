"""Page Object da tabela paginada de registros."""

from __future__ import annotations

from playwright.sync_api import Locator

from paginas.base import PaginaComAbas


class PaginaRegistros(PaginaComAbas):
    """Tabela com paginação.

    Uma tabela HTML bem escrita já vem com papéis prontos — `table`, `row`,
    `cell`, `columnheader`. Usar `get_by_role("row")` em vez de
    `tbody tr` significa que o teste não se importa se amanhã as linhas
    passarem a ser divs com `role="row"`, ou se um `<tfoot>` for adicionado.
    """

    def tabela(self) -> Locator:
        return self.pagina.get_by_role("table", name="Registros de vendas")

    def cabecalhos(self) -> Locator:
        return self.tabela().get_by_role("columnheader")

    def linhas(self) -> Locator:
        """Só as linhas de dados — o cabeçalho fica de fora.

        `rowgroup` distingue `<thead>` de `<tbody>`; pegar `.last` evita
        depender de posição numérica dentro da tabela.
        """
        return self.tabela().get_by_role("rowgroup").last.get_by_role("row")

    def celulas_da_linha(self, indice: int) -> Locator:
        return self.linhas().nth(indice).get_by_role("cell")

    def indicador_de_pagina(self) -> Locator:
        return self.pagina.get_by_role("status", name="Página atual")

    def botao_anterior(self) -> Locator:
        return self.pagina.get_by_role("button", name="Anterior", exact=True)

    def botao_proxima(self) -> Locator:
        return self.pagina.get_by_role("button", name="Próxima", exact=True)

    def aviso_de_falha(self) -> Locator:
        return self.pagina.get_by_role("alert").filter(
            has_text="Não foi possível carregar os registros."
        )

    # -------------------------------------------------------------- ações --
    def proxima_pagina(self) -> "PaginaRegistros":
        self.botao_proxima().click()
        return self

    def pagina_anterior(self) -> "PaginaRegistros":
        self.botao_anterior().click()
        return self

    def clientes_visiveis(self) -> list[str]:
        """A coluna 'Cliente' da página atual."""
        return [
            texto.strip()
            for texto in self.linhas().evaluate_all(
                "linhas => linhas.map(l => l.cells[1].textContent)"
            )
        ]
