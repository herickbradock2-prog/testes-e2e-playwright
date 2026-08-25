"""Servidor HTTP da aplicação de exemplo — apenas biblioteca padrão.

A aplicação existe para que a suíte de testes tenha algo *real* para exercitar:
um navegador de verdade, falando HTTP de verdade, com uma interface que tem
estado, atraso de carregamento, validação e paginação.

Não há framework algum aqui: `http.server`, `json`, `threading` e nada mais.

Uso manual:

    python -m app.servidor            # sobe em http://127.0.0.1:8000
    python -m app.servidor --porta 0  # porta livre escolhida pelo sistema

Uso nos testes (ver `tests/conftest.py`):

    from app.servidor import ServidorApp

    with ServidorApp() as servidor:
        print(servidor.url)
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DIRETORIO_ESTATICO = Path(__file__).resolve().parent / "static"

#: Credenciais aceitas pelo login simulado.
CREDENCIAIS = {
    "ana": ("senha123", "Ana Ribeiro"),
    "bruno": ("senha123", "Bruno Tavares"),
}

#: Tarefas com que toda sessão nova começa.
TAREFAS_INICIAIS = [
    {"id": 1, "titulo": "Revisar o relatório trimestral", "concluida": False},
    {"id": 2, "titulo": "Responder o e-mail do fornecedor", "concluida": False},
    {"id": 3, "titulo": "Agendar a reunião de equipe", "concluida": True},
]

#: Registros da tabela paginada (18 linhas, 5 por página → 4 páginas).
_CIDADES = ["Belo Horizonte", "Curitiba", "Recife", "Porto Alegre", "Salvador", "Manaus"]
_CLIENTES = [
    "Padaria Aurora", "Gráfica Meridiano", "Ateliê Corrente", "Livraria Sereno",
    "Marcenaria Bonfim", "Café Palmeira", "Ótica Vertente", "Floricultura Ipê",
    "Bicicletaria Norte", "Sapataria Lume", "Papelaria Cravo", "Queijaria Serrana",
    "Malharia Vento", "Cerâmica Barro", "Doceria Açaí", "Tinturaria Clara",
    "Serralheria Pico", "Confeitaria Aurora",
]
REGISTROS = [
    {
        "id": 100 + i,
        "cliente": nome,
        "cidade": _CIDADES[i % len(_CIDADES)],
        "valor": round(120.5 + i * 37.25, 2),
    }
    for i, nome in enumerate(_CLIENTES)
]

POR_PAGINA = 5

#: Atraso artificial padrão (ms) do endpoint de tarefas. Existe para que a
#: suíte possa provar que a espera automática do Playwright resolve estados de
#: carregamento sem nenhum `time.sleep`.
ATRASO_PADRAO_MS = 400
ATRASO_MAXIMO_MS = 8000


def protocolo_para(nome: str, email: str) -> str:
    """Protocolo determinístico — testes precisam poder prever a resposta."""
    semente = f"{nome.strip().lower()}|{email.strip().lower()}"
    numero = sum(ord(c) * (i + 1) for i, c in enumerate(semente)) % 10000
    return f"CT-{numero:04d}"


def validar_contato(dados: dict) -> dict[str, str]:
    """Validação do formulário de contato, espelhada no cliente (`app.js`).

    Retorna um dicionário campo → mensagem. Vazio significa "tudo certo".
    """
    erros: dict[str, str] = {}
    nome = str(dados.get("nome", "")).strip()
    email = str(dados.get("email", "")).strip()
    idade_bruta = str(dados.get("idade", "")).strip()
    mensagem = str(dados.get("mensagem", "")).strip()

    if len(nome) < 3:
        erros["nome"] = "Informe um nome com pelo menos 3 caracteres."

    if "@" not in email or "." not in email.split("@")[-1] or email.startswith("@"):
        erros["email"] = "Informe um e-mail válido."

    try:
        idade = int(idade_bruta)
    except ValueError:
        erros["idade"] = "A idade deve estar entre 18 e 120."
    else:
        if not 18 <= idade <= 120:
            erros["idade"] = "A idade deve estar entre 18 e 120."

    if len(mensagem) < 10:
        erros["mensagem"] = "A mensagem deve ter pelo menos 10 caracteres."

    return erros


class _Manipulador(BaseHTTPRequestHandler):
    """Rotas da aplicação. Deliberadamente pequeno e sem estado no servidor.

    Todo o estado do usuário (sessão e tarefas) vive no `localStorage` do
    navegador. Isso não é preguiça: é o que torna o isolamento entre testes
    verificável — um contexto novo do Playwright é, por construção, um usuário
    novo, sem resíduo do teste anterior.
    """

    protocol_version = "HTTP/1.1"
    server_version = "AppExemploE2E/1.0"

    # ------------------------------------------------------------------ infra
    def log_message(self, formato: str, *args) -> None:  # noqa: A002
        """Silencia o log padrão para não poluir a saída do pytest."""
        if getattr(self.server, "verboso", False):
            super().log_message(formato, *args)

    def _responder(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, dados: object) -> None:
        self._responder(status, json.dumps(dados, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _corpo_json(self) -> dict:
        tamanho = int(self.headers.get("Content-Length") or 0)
        if not tamanho:
            return {}
        try:
            return json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def _arquivo_estatico(self, nome: str) -> None:
        caminho = (DIRETORIO_ESTATICO / nome).resolve()
        if not str(caminho).startswith(str(DIRETORIO_ESTATICO)) or not caminho.is_file():
            self._responder(404, b"nao encontrado", "text/plain; charset=utf-8")
            return
        tipo, _ = mimetypes.guess_type(caminho.name)
        if tipo and tipo.startswith("text/"):
            tipo = f"{tipo}; charset=utf-8"
        self._responder(200, caminho.read_bytes(), tipo or "application/octet-stream")

    # ------------------------------------------------------------------ rotas
    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        rota = url.path
        parametros = parse_qs(url.query)

        if rota in ("/", "/index.html"):
            self._arquivo_estatico("index.html")
        elif rota.startswith("/static/"):
            self._arquivo_estatico(rota[len("/static/"):])
        elif rota == "/api/tarefas":
            self._api_tarefas(parametros)
        elif rota == "/api/registros":
            self._api_registros(parametros)
        elif rota == "/api/saude":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"erro": "rota desconhecida"})

    def do_POST(self) -> None:  # noqa: N802
        rota = urlparse(self.path).path
        if rota == "/api/login":
            self._api_login()
        elif rota == "/api/contato":
            self._api_contato()
        else:
            self._json(404, {"erro": "rota desconhecida"})

    # ------------------------------------------------------------- handlers
    def _api_tarefas(self, parametros: dict) -> None:
        """Devolve a semente de tarefas — de propósito, devagar.

        O atraso é o coração do teste de espera automática. Ele é configurável
        pela query `?atraso=<ms>` para que um teste possa torná-lo grande o
        bastante para ser inequívoco.
        """
        try:
            atraso = int(parametros.get("atraso", [ATRASO_PADRAO_MS])[0])
        except (ValueError, TypeError):
            atraso = ATRASO_PADRAO_MS
        atraso = max(0, min(atraso, ATRASO_MAXIMO_MS))
        time.sleep(atraso / 1000)
        self._json(200, {"tarefas": TAREFAS_INICIAIS, "atraso_ms": atraso})

    def _api_registros(self, parametros: dict) -> None:
        try:
            pagina = int(parametros.get("pagina", ["1"])[0])
        except (ValueError, TypeError):
            pagina = 1
        total_paginas = max(1, -(-len(REGISTROS) // POR_PAGINA))
        pagina = max(1, min(pagina, total_paginas))
        inicio = (pagina - 1) * POR_PAGINA
        self._json(200, {
            "pagina": pagina,
            "total_paginas": total_paginas,
            "total_registros": len(REGISTROS),
            "registros": REGISTROS[inicio:inicio + POR_PAGINA],
        })

    def _api_login(self) -> None:
        dados = self._corpo_json()
        usuario = str(dados.get("usuario", "")).strip().lower()
        senha = str(dados.get("senha", ""))
        registro = CREDENCIAIS.get(usuario)
        if registro is None or registro[0] != senha:
            self._json(401, {"ok": False, "erro": "Usuário ou senha inválidos."})
            return
        self._json(200, {"ok": True, "usuario": usuario, "nome": registro[1]})

    def _api_contato(self) -> None:
        dados = self._corpo_json()
        erros = validar_contato(dados)
        if erros:
            self._json(422, {"ok": False, "erros": erros})
            return
        self._json(200, {
            "ok": True,
            "protocolo": protocolo_para(str(dados.get("nome", "")), str(dados.get("email", ""))),
        })


class ServidorApp:
    """Sobe a aplicação numa thread e expõe a URL base.

    Porta 0 significa "o sistema operacional escolhe uma porta livre". É o que
    permite rodar a suíte em paralelo (`pytest -n auto`) sem que dois workers
    briguem pela mesma porta.
    """

    def __init__(self, porta: int = 0, host: str = "127.0.0.1", verboso: bool = False) -> None:
        self._servidor = ThreadingHTTPServer((host, porta), _Manipulador)
        self._servidor.daemon_threads = True
        self._servidor.verboso = verboso  # type: ignore[attr-defined]
        self._thread: threading.Thread | None = None
        self.host, self.porta = self._servidor.server_address[0], self._servidor.server_address[1]

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.porta}"

    def iniciar(self) -> "ServidorApp":
        self._thread = threading.Thread(target=self._servidor.serve_forever, daemon=True)
        self._thread.start()
        return self

    def parar(self) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)

    def __enter__(self) -> "ServidorApp":
        return self.iniciar()

    def __exit__(self, *_) -> None:
        self.parar()


def main() -> None:
    analisador = argparse.ArgumentParser(description="Aplicação de exemplo para a suíte E2E.")
    analisador.add_argument("--porta", type=int, default=8000, help="porta (0 = livre)")
    analisador.add_argument("--verboso", action="store_true", help="mostra o log de requisições")
    argumentos = analisador.parse_args()

    servidor = ServidorApp(porta=argumentos.porta, verboso=argumentos.verboso)
    servidor.iniciar()
    print(f"Aplicação de exemplo em {servidor.url}  (Ctrl+C para parar)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nEncerrando…")
    finally:
        servidor.parar()


if __name__ == "__main__":
    main()
