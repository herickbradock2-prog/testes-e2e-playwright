"""Page Object da lista de tarefas."""

from __future__ import annotations

from playwright.sync_api import Locator

from paginas.base import PaginaComAbas

#: Nomes aceitos por `filtrar()` → rótulo do botão na interface.
FILTROS = {
    "todas": "Todas",
    "pendentes": "Pendentes",
    "concluidas": "Concluídas",
}


class PaginaTarefas(PaginaComAbas):
    """Lista de tarefas: adicionar, concluir, remover e filtrar.

    Cada tarefa expõe dois controles com nome acessível derivado do próprio
    título — a caixa de seleção (nomeada pelo `<label>`) e o botão de remover
    (nomeado por `aria-label="Remover <título>"`). Por isso o teste pede
    "a caixa da tarefa Comprar pão" em vez de "a terceira caixa da lista": o
    primeiro pedido continua correto depois de reordenar ou filtrar a lista,
    o segundo não.
    """

    # ---------------------------------------------------------- carregando --
    def indicador_de_carregamento(self) -> Locator:
        return self.pagina.get_by_role("status", name="Carregando tarefas")

    def aviso_de_falha(self) -> Locator:
        return self.pagina.get_by_role("alert").filter(
            has_text="Não foi possível carregar suas tarefas."
        )

    def botao_tentar_novamente(self) -> Locator:
        return self.pagina.get_by_role("button", name="Tentar novamente", exact=True)

    # -------------------------------------------------------------- lista --
    def campo_nova_tarefa(self) -> Locator:
        return self.pagina.get_by_label("Nova tarefa", exact=True)

    def botao_adicionar(self) -> Locator:
        return self.pagina.get_by_role("button", name="Adicionar", exact=True)

    def lista(self) -> Locator:
        return self.pagina.get_by_role("list", name="Lista de tarefas")

    def itens(self) -> Locator:
        return self.lista().get_by_role("listitem")

    def caixa_da_tarefa(self, titulo: str) -> Locator:
        return self.pagina.get_by_role("checkbox", name=titulo, exact=True)

    def botao_remover(self, titulo: str) -> Locator:
        return self.pagina.get_by_role("button", name=f"Remover {titulo}", exact=True)

    def resumo(self) -> Locator:
        return self.pagina.get_by_role("status", name="Resumo das tarefas")

    def aviso_de_lista_vazia(self) -> Locator:
        return self.pagina.get_by_text("Nenhuma tarefa neste filtro.")

    def erro_de_tarefa(self) -> Locator:
        return self.pagina.get_by_role("alert").filter(
            has_text="Escreva o que precisa ser feito."
        )

    # ------------------------------------------------------------ filtros --
    def botao_de_filtro(self, nome: str) -> Locator:
        return self.pagina.get_by_role("button", name=FILTROS[nome], exact=True)

    def filtrar(self, nome: str) -> "PaginaTarefas":
        self.botao_de_filtro(nome).click()
        return self

    # -------------------------------------------------------------- ações --
    def adicionar(self, titulo: str) -> "PaginaTarefas":
        self.campo_nova_tarefa().fill(titulo)
        self.botao_adicionar().click()
        return self

    def concluir(self, titulo: str) -> "PaginaTarefas":
        self.caixa_da_tarefa(titulo).check()
        return self

    def reabrir(self, titulo: str) -> "PaginaTarefas":
        self.caixa_da_tarefa(titulo).uncheck()
        return self

    def remover(self, titulo: str) -> "PaginaTarefas":
        self.botao_remover(titulo).click()
        return self

    # ------------------------------------------------------------ leitura --
    def titulos_visiveis(self) -> list[str]:
        """Os títulos que a lista está mostrando agora, na ordem da tela."""
        return [
            texto.strip()
            for texto in self.lista().get_by_role("checkbox").evaluate_all(
                "caixas => caixas.map(c => c.labels[0].textContent)"
            )
        ]
