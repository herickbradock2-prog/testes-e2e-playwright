"""Page Objects da aplicação de exemplo.

Uma classe por tela. Os testes importam daqui e nunca escrevem um seletor.
"""

from paginas.base import PaginaBase, PaginaComAbas
from paginas.formulario import PaginaContato
from paginas.login import PaginaLogin
from paginas.tabela import PaginaRegistros
from paginas.tarefas import PaginaTarefas

__all__ = [
    "PaginaBase",
    "PaginaComAbas",
    "PaginaContato",
    "PaginaLogin",
    "PaginaRegistros",
    "PaginaTarefas",
]
