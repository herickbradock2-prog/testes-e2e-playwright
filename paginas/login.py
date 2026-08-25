"""Page Object da tela de login."""

from __future__ import annotations

from playwright.sync_api import Locator

from paginas.base import PaginaBase


class PaginaLogin(PaginaBase):
    """Tela de entrada.

    Repare que nenhum seletor aqui é um caminho CSS. `#form-login .campo:
    nth-child(2) input` funcionaria hoje e quebraria no dia em que alguém
    inserisse um campo "lembrar-me" no meio do formulário. `get_by_label
    ("Senha")` continua certo porque descreve o que o campo *é* para quem usa a
    página, não onde ele por acaso está na árvore.
    """

    def titulo(self) -> Locator:
        return self.pagina.get_by_role("heading", name="Entrar no Tarefas")

    def campo_usuario(self) -> Locator:
        return self.pagina.get_by_label("Usuário", exact=True)

    def campo_senha(self) -> Locator:
        # `exact=True` importa: sem ele, "Senha" casaria por substring com
        # qualquer outro rótulo que contivesse a palavra.
        return self.pagina.get_by_label("Senha", exact=True)

    def botao_entrar(self) -> Locator:
        return self.pagina.get_by_role("button", name="Entrar", exact=True)

    def mensagem_de_erro(self) -> Locator:
        return self.pagina.get_by_role("alert")

    # ------------------------------------------------------------- ações ---
    def preencher(self, usuario: str, senha: str) -> "PaginaLogin":
        self.campo_usuario().fill(usuario)
        self.campo_senha().fill(senha)
        return self

    def enviar(self) -> "PaginaTarefas":
        """Envia o formulário e devolve o Page Object da tela seguinte.

        Devolver a próxima página é o que deixa o teste ler como uma frase:
        `painel = PaginaLogin(pagina).entrar("ana", "senha123")`.
        """
        from paginas.tarefas import PaginaTarefas

        self.botao_entrar().click()
        return PaginaTarefas(self.pagina)

    def entrar(self, usuario: str = "ana", senha: str = "senha123") -> "PaginaTarefas":
        return self.preencher(usuario, senha).enviar()


if False:  # pragma: no cover
    from paginas.tarefas import PaginaTarefas
