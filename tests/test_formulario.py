"""Formulário de contato: validação campo a campo e envio bem-sucedido."""

from playwright.sync_api import expect

from paginas.tarefas import PaginaTarefas

ERRO_NOME = "Informe um nome com pelo menos 3 caracteres."
ERRO_EMAIL = "Informe um e-mail válido."
ERRO_IDADE = "A idade deve estar entre 18 e 120."
ERRO_MENSAGEM = "A mensagem deve ter pelo menos 10 caracteres."


def test_enviar_o_formulario_vazio_lista_todos_os_erros(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.enviar()

    # Todos os alertas de uma vez, na ordem do documento. Cada um é um
    # `role="alert"` — a mesma marcação que faz um leitor de tela anunciar.
    expect(contato.mensagens_de_erro()).to_have_text(
        [ERRO_NOME, ERRO_EMAIL, ERRO_IDADE, ERRO_MENSAGEM]
    )
    expect(contato.confirmacao()).to_be_hidden()


def test_um_email_sem_dominio_e_recusado(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.preencher_valido()
    contato.campo("email").fill("ana@exemplo")
    contato.enviar()

    expect(contato.mensagens_de_erro()).to_have_text([ERRO_EMAIL])
    expect(contato.campo("email")).to_have_attribute("aria-invalid", "true")


def test_uma_idade_fora_da_faixa_e_recusada(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.preencher_valido()
    contato.campo("idade").fill("7")
    contato.enviar()

    expect(contato.mensagens_de_erro()).to_have_text([ERRO_IDADE])


def test_uma_mensagem_curta_demais_e_recusada(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.preencher_valido()
    contato.campo("mensagem").fill("oi")
    contato.enviar()

    expect(contato.mensagens_de_erro()).to_have_text([ERRO_MENSAGEM])


def test_corrigir_o_campo_apaga_o_erro_correspondente(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.enviar()
    expect(contato.mensagens_de_erro()).to_have_count(4)

    contato.campo("nome").fill("Ana Ribeiro")
    contato.enviar()

    expect(contato.mensagens_de_erro()).to_have_count(3)
    expect(contato.campo("nome")).not_to_have_attribute("aria-invalid", "true")


def test_um_formulario_valido_e_aceito_com_protocolo(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.preencher_valido().enviar()

    # O protocolo é determinístico no servidor, então o teste pode afirmá-lo
    # inteiro em vez de se contentar com "apareceu alguma coisa".
    expect(contato.confirmacao()).to_have_text("Mensagem enviada. Protocolo CT-8169.")
    expect(contato.mensagens_de_erro()).to_have_count(0)


def test_o_formulario_e_limpo_depois_de_um_envio_aceito(painel: PaginaTarefas):
    contato = painel.ir_para_contato()
    contato.preencher_valido().enviar()
    expect(contato.confirmacao()).to_be_visible()

    for campo in ("nome", "email", "idade", "mensagem"):
        expect(contato.campo(campo)).to_have_value("")
