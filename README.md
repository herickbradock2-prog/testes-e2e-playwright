# Testes E2E com Playwright

Uma suíte de testes ponta a ponta em Python + Playwright, escrita sobre uma
aplicação web de exemplo que vem no próprio repositório.

O objetivo não é mostrar que dá para automatizar um navegador — isso qualquer
tutorial mostra. O objetivo é mostrar as decisões que separam uma suíte E2E em
que se confia de uma suíte que o time aprende a ignorar: seletores que
sobrevivem a mudanças de layout, espera baseada em fatos e não em cronômetro,
isolamento real entre testes, e evidência automática quando algo quebra.

A aplicação de exemplo — login, lista de tarefas, filtro, formulário com
validação e tabela paginada — é servida por um `http.server` da biblioteca
padrão. Sem framework, sem banco, sem rede externa. Ela existe para que os
testes tenham algo real para exercitar, incluindo um atraso artificial no
carregamento e um caminho de erro de API.

---

## O que tem aqui

| Caminho | O que é |
| --- | --- |
| `app/servidor.py` | Servidor HTTP da aplicação de exemplo (só biblioteca padrão) |
| `app/static/index.html` | A interface: login, tarefas, contato, registros |
| `app/static/app.js` | Comportamento em JavaScript puro, estado no `localStorage` |
| `app/static/estilo.css` | Folha de estilo — nenhuma classe daqui aparece nos testes |
| `paginas/base.py` | `PaginaBase` e `PaginaComAbas`: navegação comum |
| `paginas/login.py` | Page Object da tela de entrada |
| `paginas/tarefas.py` | Page Object da lista de tarefas e do filtro |
| `paginas/formulario.py` | Page Object do formulário de contato |
| `paginas/tabela.py` | Page Object da tabela paginada |
| `tests/conftest.py` | Fixtures (servidor, navegador, contexto, página) e captura de evidência |
| `tests/test_login.py` | Autenticação: sucesso, erro, campos vazios, sair |
| `tests/test_tarefas.py` | Adicionar, concluir, reabrir, remover, contagem |
| `tests/test_filtro.py` | Todas / Pendentes / Concluídas |
| `tests/test_espera.py` | Espera automática contra o atraso artificial |
| `tests/test_isolamento.py` | Prova de que cada teste começa do zero |
| `tests/test_formulario.py` | Validação campo a campo e envio aceito |
| `tests/test_tabela.py` | Paginação, células e a regressão de uma corrida real |
| `tests/test_rede.py` | `page.route`: 500, abort e resposta fabricada |
| `tests/test_acessibilidade.py` | Fluxo principal operado só com o teclado |
| `tests/test_evidencia.py` | Screenshot + HTML na falha (com um `xfail` proposital) |
| `pytest.ini` | Configuração do pytest |
| `requirements.txt` | Dependências da suíte |

---

## Instalação

```bash
git clone <url-do-repositorio>
cd testes-e2e-playwright

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium
```

O `playwright install chromium` baixa o navegador que o Playwright vai dirigir
(~150 MB). É preciso rodá-lo uma vez por máquina.

> No ambiente onde este repositório foi desenvolvido os navegadores **já
> estavam instalados**, apontados por `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`,
> e portanto `playwright install` **não foi executado** aqui. O comando está
> documentado para quem clonar o repositório do zero. Se você usa um diretório
> de navegadores compartilhado, basta exportar a mesma variável e pular o
> download.

A aplicação de exemplo não precisa de instalação nenhuma: ela usa apenas a
biblioteca padrão do Python e é iniciada pela própria suíte.

---

## Como rodar

```bash
# a suíte inteira
pytest

# em paralelo (um processo por núcleo)
pytest -n auto

# um arquivo, ou um teste
pytest tests/test_espera.py
pytest -k isolamento

# vendo o navegador trabalhar, em câmera lenta
E2E_HEADED=1 E2E_SLOW_MO=300 pytest tests/test_acessibilidade.py
```

Para abrir a aplicação de exemplo no seu próprio navegador e mexer nela à mão:

```bash
python -m app.servidor          # http://127.0.0.1:8000
```

Entre com `ana` / `senha123`. A query `?atraso=3000` deixa o carregamento das
tarefas lento de propósito, se você quiser ver o estado que os testes de espera
exercitam.

---

## Exemplo de uso

Saída real de `pytest` neste repositório:

```
$ pytest
============================= test session starts ==============================
platform linux -- Python 3.11.15, pytest-9.1.1, pluggy-1.6.0
rootdir: /home/claude/repos3/testes-e2e-playwright
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.13.0, asyncio-1.4.0, xdist-3.8.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 57 items

tests/test_acessibilidade.py ......                                      [ 10%]
tests/test_espera.py ....                                                [ 17%]
tests/test_evidencia.py x..                                              [ 22%]
tests/test_filtro.py .....                                               [ 31%]
tests/test_formulario.py .......                                         [ 43%]
tests/test_isolamento.py ....                                            [ 50%]
tests/test_login.py .....                                                [ 59%]
tests/test_rede.py .....                                                 [ 68%]
tests/test_tabela.py ........                                            [ 82%]
tests/test_tarefas.py ..........                                         [100%]

=========================== short test summary info ============================
XFAIL tests/test_evidencia.py::test_falha_de_proposito_para_gerar_evidencia - falha proposital: demonstra a captura de evidência
=================== 56 passed, 1 xfailed in 74.15s (0:01:14) ===================
```

O `x` em `test_evidencia.py` é o teste propositalmente falho que demonstra a
captura de evidência. Ele está marcado com `xfail`, então a suíte fecha verde e
o processo sai com código 0.

---

## Práticas que tornam E2E confiável

### 1. Seletores por papel e texto acessível

Um seletor CSS descreve *onde* o elemento está na árvore e *como* ele foi
estilizado. Nenhuma dessas duas coisas é o que o teste quer dizer.

```python
# frágil — quebra na primeira mudança de estilo ou de marcação
pagina.click(".btn-primary > span:nth-child(2)")

# robusto — descreve o que o usuário vê e o que o botão faz
pagina.get_by_role("button", name="Adicionar", exact=True).click()
```

`.btn-primary > span:nth-child(2)` deixa de funcionar quando alguém renomeia a
classe para `.botao-principal`, quando o designer troca o framework de CSS,
quando um ícone `<span>` é inserido antes do texto, ou quando o `<span>` interno
some porque o texto passou a ficar direto no botão. Nada disso muda o
comportamento do produto — e mesmo assim o teste falha. Pior: falha com uma
mensagem que não ajuda ("elemento não encontrado"), e o time aprende que testes
E2E quebram sozinhos.

`get_by_role("button", name="Adicionar")` só quebra quando o botão deixa de ser
um botão ou deixa de se chamar "Adicionar" — que são mudanças de comportamento
de verdade, exatamente as que um teste deve pegar.

Há um segundo ganho, menos óbvio: o seletor por papel usa a mesma árvore de
acessibilidade que um leitor de tela. Um botão que o Playwright não acha por
papel é, quase sempre, um botão que um leitor de tela também não sabe anunciar.
A suíte vira uma verificação de acessibilidade de graça — e `tests/test_acessibilidade.py`
leva isso a sério, exigindo que nenhum controle visível fique sem nome:

```python
def test_todo_controle_do_painel_tem_nome_acessivel(painel, pagina):
    anonimos = pagina.evaluate(""" ... """)
    assert anonimos == [], f"controles sem nome acessível: {anonimos}"
```

Dois detalhes da API que valem registrar, porque os dois já custaram tempo aqui:

- `name=` casa por **substring** por padrão. `get_by_label("E-mail")` chegou a
  casar com a tarefa "Responder o e-mail do fornecedor" e derrubar o teste com
  *strict mode violation*. Por isso os Page Objects usam `exact=True`.
- Elementos com `display: none` saem do cálculo do nome acessível, então os
  seletores por papel já ficam restritos à tela visível — não é preciso limitar
  a busca a uma seção.

### 2. Espera automática, nunca `sleep`

`time.sleep` é a origem mais comum de teste instável, e a razão é aritmética.
Um sleep fixo aposta que a aplicação vai responder em menos de N segundos —
sempre, em toda máquina, sob qualquer carga. Essa aposta tem dois jeitos de dar
errado, e os dois são ruins:

- **Curto demais** em algum ambiente — a CI sob carga, o notebook com a bateria
  no fim, o dia em que o banco está mais lento. O teste falha sem nenhum bug
  existir. É o famoso "roda de novo que passa", que ensina o time a ignorar
  falhas vermelhas. A partir daí a suíte parou de servir para alguma coisa.
- **Longo demais** no resto do tempo — e ele é longo demais quase sempre,
  porque para não ser curto demais você precisa dimensioná-lo pelo pior caso.
  Trinta testes com `sleep(2)` são um minuto de espera pura por execução, quase
  toda ela desperdiçada.

E não existe número que resolva: qualquer valor grande o bastante para ser
seguro é grande demais para ser rápido. O problema não é escolher mal a
constante, é usar uma constante.

A espera do Playwright inverte a lógica: em vez de dormir um tempo, ela repete
a verificação até o fato acontecer ou o prazo estourar. Uma condição que fica
verdadeira em 30 ms custa 30 ms; o timeout só é gasto quando algo está de fato
quebrado.

```python
# nunca faça isso
tarefas.entrar()
time.sleep(2)                                  # e se hoje demorar 2,1s?
assert pagina.is_visible("#lista li")          # olha uma vez e desiste

# faça isso
tarefas = pagina_login.entrar()
expect(tarefas.caixa_da_tarefa("Revisar o relatório trimestral")).to_be_visible()
```

A aplicação tem um atraso artificial configurável justamente para que isso possa
ser **provado**, não só afirmado. Este teste mede o tempo e demonstra as duas
metades do argumento — que a espera realmente cobriu o atraso do servidor, e
que um sleep curto teria falhado ali:

```python
def test_a_espera_automatica_cobre_um_atraso_que_um_sleep_curto_perderia(pagina_login):
    inicio = time.monotonic()
    tarefas = pagina_login.abrir(atraso_ms=2000).entrar()

    # Instantâneo: o DOM ainda não tem a tarefa. É exatamente o momento em que
    # um teste baseado em pausa fixa curta olharia — e concluiria errado.
    assert tarefas.caixa_da_tarefa(PRIMEIRA_TAREFA).count() == 0

    expect(tarefas.caixa_da_tarefa(PRIMEIRA_TAREFA)).to_be_visible()
    decorrido = time.monotonic() - inicio

    assert decorrido >= 1.5    # esperou o atraso do servidor…
    assert decorrido < 10.0    # …e não o teto do timeout
```

Não há um único `time.sleep` nesta suíte. O módulo `time` aparece só em
`tests/test_espera.py`, e só para **medir**.

A espera vale também para as ações, não só para as asserções: `click` espera o
elemento existir, ficar visível, parar de se mover e ficar habilitado antes de
mandar o evento. Foi isso que tornou determinístico o teste de três cliques
seguidos na paginação (ver a seção seguinte).

### 3. Isolamento entre testes

Toda a sessão e todas as tarefas da aplicação vivem no `localStorage`. Um
contexto novo do Playwright é um perfil limpo — sem cookies, sem
`localStorage`, sem cache. Então "um contexto por teste" e "um usuário novo por
teste" passam a ser a mesma coisa, e o isolamento deixa de depender de alguém
lembrar de limpar o estado.

```python
@pytest.fixture                       # escopo de função: um por teste
def contexto(navegador, servidor):
    instancia = navegador.new_context(base_url=servidor.url, locale="pt-BR")
    instancia.set_default_timeout(TIMEOUT_MS)
    yield instancia
    instancia.close()                 # todo o estado do usuário morre aqui
```

A escolha de escopo é o ponto inteiro da fixture:

| Fixture | Escopo | Por quê |
| --- | --- | --- |
| `servidor` | sessão | subir um HTTP server por teste é desperdício puro |
| `driver_playwright` | sessão | idem para o driver |
| `navegador` | sessão | lançar Chromium custa caro; 57 vezes, mais ainda |
| `contexto` | **teste** | é aqui que mora o estado do usuário — e ele precisa morrer |
| `pagina` | **teste** | uma aba nova, e a captura de evidência no teardown |

A linha entre "sessão" e "teste" é a linha entre *caro e imutável* e *estado do
usuário*.

E isso é verificado, não prometido. Dois testes criam a **mesma** tarefa e
afirmam que ela existe exatamente uma vez — se o contexto virasse `scope="session"`
para "economizar tempo", o segundo a rodar encontraria duas e falharia:

```python
TAREFA_DISPUTADA = "Tarefa que só pode existir uma vez"

def test_isolamento_parte_um(painel):
    painel.adicionar(TAREFA_DISPUTADA)
    expect(painel.caixa_da_tarefa(TAREFA_DISPUTADA)).to_have_count(1)
    expect(painel.itens()).to_have_count(4)

def test_isolamento_parte_dois(painel):
    painel.adicionar(TAREFA_DISPUTADA)
    expect(painel.caixa_da_tarefa(TAREFA_DISPUTADA)).to_have_count(1)
    expect(painel.itens()).to_have_count(4)
```

Há ainda uma prova em dois atos: um teste suja o `localStorage` de propósito, o
seguinte confere que não sobrou nada.

**É esse isolamento que permite rodar em paralelo.** `pytest -n auto` distribui
os testes entre processos; cada worker sobe o seu próprio servidor na porta 0
(livre, escolhida pelo sistema) e o seu próprio Chromium. Testes que
compartilhassem estado — um usuário fixo no banco, uma porta fixa, um arquivo
temporário de nome fixo — passariam em série e falhariam de forma aleatória em
paralelo. A execução paralela não é só uma otimização: é um teste do
isolamento. Nesta máquina (2 núcleos), `-n 4` leva a suíte de 74s para 23s.

### 4. Page Object Model

Uma classe por tela, e nenhum seletor fora da pasta `paginas/`. O teste diz *o
que* quer; a classe sabe *onde* clicar.

```python
class PaginaTarefas(PaginaComAbas):
    def campo_nova_tarefa(self):
        return self.pagina.get_by_label("Nova tarefa", exact=True)

    def botao_adicionar(self):
        return self.pagina.get_by_role("button", name="Adicionar", exact=True)

    def caixa_da_tarefa(self, titulo):
        return self.pagina.get_by_role("checkbox", name=titulo, exact=True)

    def adicionar(self, titulo):
        self.campo_nova_tarefa().fill(titulo)
        self.botao_adicionar().click()
        return self
```

O teste correspondente não menciona um seletor sequer:

```python
def test_adicionar_uma_tarefa_a_coloca_no_fim_da_lista(painel):
    painel.adicionar("Comprar café para o escritório")

    expect(painel.caixa_da_tarefa("Comprar café para o escritório")).to_be_visible()
    expect(painel.itens()).to_have_count(4)
    expect(painel.resumo()).to_have_text("3 pendentes de 4")
```

O ganho aparece no dia em que a interface muda. Se o rótulo "Nova tarefa" virar
"O que precisa ser feito?", você conserta **uma linha** em `paginas/tarefas.py`
— não trinta linhas espalhadas por dez arquivos de teste. E os métodos que
navegam devolvem o Page Object da tela seguinte, o que faz o teste ler como uma
frase: `contato = painel.ir_para_contato()`.

### 5. Interceptação de rede

`page.route` põe o teste entre o navegador e a rede: dá para responder 500,
abortar a conexão ou fabricar um corpo — sem tocar na aplicação real. O caminho
de erro é o menos exercitado à mão e o mais fácil de quebrar sem ninguém notar.

```python
def responder_com_erro(rota, *_ignorado):
    rota.fulfill(status=500, content_type="application/json; charset=utf-8",
                 body='{"erro": "indisponível"}')

def test_falha_ao_carregar_tarefas_mostra_o_aviso_e_nao_a_lista(pagina, pagina_login):
    # a rota precisa existir ANTES da requisição acontecer
    pagina.route("**/api/tarefas*", responder_com_erro)

    tarefas = pagina_login.entrar()

    expect(tarefas.aviso_de_falha()).to_be_visible()
    expect(tarefas.campo_nova_tarefa()).to_be_hidden()
```

O `*_ignorado` não é enfeite. O Playwright inspeciona a assinatura do handler:
se ela aceita dois argumentos, ele chama `handler(route, request)`. Um segundo
parâmetro **com valor padrão** — `def handler(rota, status=500)` — conta como
"aceita dois", e o `Request` chega no lugar do padrão. O sintoma é um
`TypeError: Object of type Request is not JSON serializable` vindo de dentro do
`fulfill`, longe da linha culpada. Aconteceu durante a escrita desta suíte.

---

## Evidência em falha

Quando um teste falha, um screenshot e o HTML da página são salvos
automaticamente em `capturas/`, antes de a aba fechar. Sem isso, uma falha em
CI vira "expected 4, got 3" e alguém precisa reproduzir tudo à mão para
descobrir o que a tela mostrava.

O mecanismo tem duas partes. Um gancho pendura o relatório de cada fase no item
do teste, porque fixtures rodam o teardown depois do relatório existir mas não o
recebem:

```python
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    saida = yield
    relatorio = saida.get_result()
    setattr(item, f"relatorio_{relatorio.when}", relatorio)
```

E a fixture `pagina` consulta esse relatório no teardown:

```python
@pytest.fixture
def pagina(contexto, request):
    aba = contexto.new_page()
    yield aba
    if _o_teste_falhou(request.node):
        salvar_evidencia(aba, request.node.name)
    aba.close()
```

Um detalhe que quase passou batido: um `xfail` **não** é registrado como
`failed`. Ele chega com outcome `"skipped"` e o atributo `wasxfail`. Sem tratar
esse caso, o teste propositalmente falho não produziria evidência nenhuma — que
é justamente o que ele existe para demonstrar:

```python
def _o_teste_falhou(item) -> bool:
    relatorio = getattr(item, "relatorio_call", None) or getattr(item, "relatorio_setup", None)
    if relatorio is None:
        return False
    return bool(relatorio.failed) or hasattr(relatorio, "wasxfail")
```

A demonstração é `test_falha_de_proposito_para_gerar_evidencia`, marcado com
`xfail(strict=True)` — ele precisa falhar, e `strict` faz a suíte quebrar se um
dia ele passar, o que significaria que a demonstração parou de demonstrar.

Depois de uma execução, `capturas/` contém exatamente os arquivos daquele
teste:

```
$ ls -la capturas/
-rw-r--r-- 1 root root  6975 Aug 25 15:51 20260825-155115_gw3_test_falha_de_proposito_para_gerar_evidencia.html
-rw-r--r-- 1 root root 47715 Aug 25 15:51 20260825-155115_gw3_test_falha_de_proposito_para_gerar_evidencia.png
```

O `gw3` no nome é o identificador do worker do `pytest-xdist`. Sem ele, dois
workers que falhassem no mesmo segundo escreveriam no mesmo arquivo e um
sobrescreveria o outro. O PNG mostra a lista com as 4 tarefas e o resumo "3
pendentes de 4" — o estado exato no instante da falha —, e o HTML permite
inspecionar a árvore sem reproduzir nada.

O diretório é criado sob demanda e está no `.gitignore`, junto com
`test-results/`.

---

## Testes

São **57 testes**, distribuídos assim:

| Arquivo | Testes | Cobre |
| --- | --- | --- |
| `test_acessibilidade.py` | 6 | Tab, Enter, Espaço, setas; nomes acessíveis |
| `test_espera.py` | 4 | Estado de carregamento, reavaliação, ação que espera |
| `test_evidencia.py` | 3 | Captura na falha (1 `xfail` proposital) |
| `test_filtro.py` | 5 | Todas / Pendentes / Concluídas, `aria-pressed` |
| `test_formulario.py` | 7 | Validação por campo, correção, envio aceito |
| `test_isolamento.py` | 4 | Estado zerado entre testes |
| `test_login.py` | 5 | Sucesso, senha errada, campos vazios, sair |
| `test_rede.py` | 5 | 500, abort, resposta fabricada, recuperação |
| `test_tabela.py` | 8 | Paginação, células, corrida de cliques rápidos |
| `test_tarefas.py` | 10 | Adicionar, concluir, reabrir, remover, contagem |

Saída real da execução em série (a mesma da seção "Exemplo de uso"):

```
=================== 56 passed, 1 xfailed in 74.15s (0:01:14) ===================
```

Saída real da execução em paralelo:

```
$ pytest -n 4
============================= test session starts ==============================
platform linux -- Python 3.11.15, pytest-9.1.1, pluggy-1.6.0
rootdir: /home/claude/repos3/testes-e2e-playwright
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.13.0, asyncio-1.4.0, xdist-3.8.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
created: 4/4 workers
4 workers [57 items]

...................................x.....................                [100%]
=========================== short test summary info ============================
XFAIL tests/test_evidencia.py::test_falha_de_proposito_para_gerar_evidencia - falha proposital: demonstra a captura de evidência
======================== 56 passed, 1 xfailed in 23.18s ========================
```

### Um bug real que a suíte encontrou

`test_a_ultima_pagina_tem_o_resto_e_desabilita_proxima` falhou na primeira
execução completa, com "Página 3 de 4" onde se esperava "Página 4 de 4". Não
era instabilidade: a aplicação calculava a próxima página a partir de uma
variável que só era atualizada quando a resposta chegava, então três cliques
rápidos em "Próxima" liam o valor antigo e pediam a mesma página duas vezes. O
usuário clicava três vezes e avançava duas.

A correção foi na aplicação — travar os botões de paginação enquanto a
requisição está no ar — e não no teste. Isso conserta o comportamento para quem
clica rápido e, de quebra, torna o teste determinístico: `click` espera o botão
voltar a ficar acionável, então os três cliques se serializam sozinhos.
`test_tres_cliques_seguidos_avancam_tres_paginas` ficou como regressão.

---

## Status de verificação

Tudo abaixo foi executado neste repositório, nesta máquina.

| Item | Status |
| --- | --- |
| Suíte completa em série (`pytest`) | ✅ 56 passed, 1 xfailed, 74,15s, exit 0 |
| Suíte completa em paralelo (`pytest -n 4`) | ✅ 56 passed, 1 xfailed, 23,18s |
| Suíte completa em paralelo (`pytest -n auto`, 2 workers) | ✅ 56 passed, 1 xfailed, 39,76s |
| Estabilidade (4 execuções paralelas seguidas) | ✅ 4/4 idênticas, sem intermitência |
| Navegador real (Chromium 1.56.0, headless) | ✅ todos os testes usam o navegador |
| Aplicação servida de verdade por HTTP | ✅ `http.server`, porta livre por worker |
| Captura de evidência na falha | ✅ PNG (47.715 bytes) e HTML (6.975 bytes) gerados e inspecionados |
| Servidor em modo avulso (`python -m app.servidor`) | ✅ `GET /` → 200, `/api/login` e `/api/registros` conferidos com `curl` |
| API do Playwright | ✅ conferida por introspecção antes do uso (ver "Status" abaixo) |

**Como a API foi verificada.** Antes de escrever qualquer teste, os métodos
usados foram confirmados por introspecção (`hasattr` / `inspect.signature`) e
por um script de fumaça com navegador real: `get_by_role`, `get_by_label`,
`get_by_text`, `Locator.filter`, `Locator.evaluate_all`, `Route.fulfill`,
`Route.abort`, `Page.route` / `unroute`, `Page.screenshot`, `Page.content`,
`expect.set_options` e a lista de asserções de `LocatorAssertions`. A semântica
de `name=` (substring por padrão, `exact=True` para casamento inteiro) e o
comportamento de `pytest.hookimpl(hookwrapper=True)` no pytest 9.1.1 também
foram confirmados experimentalmente, não assumidos.

**O que não foi executado.** `playwright install chromium` não foi rodado: os
navegadores já estavam presentes em `/opt/pw-browsers`, apontados por
`PLAYWRIGHT_BROWSERS_PATH`. O comando aparece nas instruções de instalação para
quem clonar o repositório, mas não foi verificado nesta máquina. A suíte também
não foi executada em Firefox ou WebKit — só Chromium está instalado aqui — nem
em Windows ou macOS. Nada foi enviado para nenhum repositório remoto.

---

## Licença

[MIT](LICENSE)
