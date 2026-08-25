"""Fundação dos Page Objects.

Um Page Object tem um trabalho só: ser o **único** lugar do repositório que
sabe como um elemento é encontrado. O teste diz *o que* quer ("entrar como
ana", "concluir a tarefa X"); a classe sabe *onde* clicar.

O ganho aparece no dia em que a interface muda. Se um rótulo virar outro, ou um
botão trocar de lugar, você conserta uma linha nesta pasta — não trinta linhas
espalhadas por dez arquivos de teste.
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class PaginaBase:
    """Comportamento comum a todas as telas."""

    def __init__(self, pagina: Page) -> None:
        self.pagina = pagina

    # ------------------------------------------------------------ navegação
    def abrir(self, atraso_ms: int | None = None) -> "PaginaBase":
        """Carrega a aplicação.

        `atraso_ms` é repassado à aplicação como query e controla o atraso
        artificial do endpoint de tarefas. Serve para tornar o estado de
        carregamento grande o bastante para um teste falar sobre ele sem
        ambiguidade.
        """
        destino = "/" if atraso_ms is None else f"/?atraso={atraso_ms}"
        self.pagina.goto(destino)
        return self

    def titulo_do_documento(self) -> str:
        return self.pagina.title()


class PaginaComAbas(PaginaBase):
    """Telas que vivem dentro do painel autenticado.

    O painel tem um cabeçalho com o usuário logado, um botão de sair e uma
    barra de abas. Tudo isso é comum às três telas internas, então mora aqui.
    """

    def nome_do_usuario_logado(self) -> Locator:
        return self.pagina.get_by_text("Sessão de")

    def botao_sair(self) -> Locator:
        return self.pagina.get_by_role("button", name="Sair", exact=True)

    def sair(self) -> None:
        self.botao_sair().click()

    # -------------------------------------------------------------- abas ---
    def aba(self, nome: str) -> Locator:
        """A aba pelo papel `tab` e pelo nome acessível visível."""
        return self.pagina.get_by_role("tab", name=nome, exact=True)

    def ir_para_tarefas(self) -> "PaginaTarefas":
        from paginas.tarefas import PaginaTarefas

        self.aba("Tarefas").click()
        return PaginaTarefas(self.pagina)

    def ir_para_contato(self) -> "PaginaContato":
        from paginas.formulario import PaginaContato

        self.aba("Contato").click()
        return PaginaContato(self.pagina)

    def ir_para_registros(self) -> "PaginaRegistros":
        from paginas.tabela import PaginaRegistros

        self.aba("Registros").click()
        return PaginaRegistros(self.pagina)


if False:  # pragma: no cover - apenas para as anotações acima
    from paginas.formulario import PaginaContato
    from paginas.tabela import PaginaRegistros
    from paginas.tarefas import PaginaTarefas
