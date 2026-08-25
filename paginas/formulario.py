"""Page Object do formulário de contato (validação)."""

from __future__ import annotations

from playwright.sync_api import Locator

from paginas.base import PaginaComAbas

#: Rótulo visível de cada campo. É por ele que os testes pedem o campo.
CAMPOS = {
    "nome": "Nome completo",
    "email": "E-mail",
    "idade": "Idade",
    "mensagem": "Mensagem",
}


class PaginaContato(PaginaComAbas):
    """Formulário com validação por campo.

    Cada mensagem de erro é um `role="alert"` ligado ao seu campo por
    `aria-describedby`. Isso significa que a mesma marcação que faz um leitor
    de tela anunciar o erro é a que permite ao teste encontrá-lo — não há uma
    "camada de teste" separada que possa divergir do produto.
    """

    def campo(self, nome: str) -> Locator:
        return self.pagina.get_by_label(CAMPOS[nome], exact=True)

    def botao_enviar(self) -> Locator:
        return self.pagina.get_by_role("button", name="Enviar mensagem", exact=True)

    def mensagens_de_erro(self) -> Locator:
        """Todos os alertas visíveis do formulário, na ordem do documento."""
        return self.pagina.get_by_role("alert")

    def confirmacao(self) -> Locator:
        return self.pagina.get_by_role("status", name="Confirmação de envio")

    def falha_de_envio(self) -> Locator:
        return self.pagina.get_by_role("alert").filter(
            has_text="Não foi possível enviar agora."
        )

    # -------------------------------------------------------------- ações --
    def preencher(
        self,
        nome: str = "",
        email: str = "",
        idade: str = "",
        mensagem: str = "",
    ) -> "PaginaContato":
        self.campo("nome").fill(nome)
        self.campo("email").fill(email)
        self.campo("idade").fill(idade)
        self.campo("mensagem").fill(mensagem)
        return self

    def enviar(self) -> "PaginaContato":
        self.botao_enviar().click()
        return self

    def preencher_valido(self) -> "PaginaContato":
        return self.preencher(
            nome="Ana Ribeiro",
            email="ana@exemplo.com",
            idade="34",
            mensagem="Gostaria de saber mais sobre os planos disponíveis.",
        )
