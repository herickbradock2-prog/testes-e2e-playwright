/*
 * Aplicação de exemplo — JavaScript puro, sem framework e sem dependências.
 *
 * Duas decisões aqui existem por causa dos testes:
 *
 *  1. Todo o estado do usuário (sessão e tarefas) vive no `localStorage`.
 *     Um contexto novo do Playwright tem `localStorage` vazio, então
 *     "contexto por teste" equivale a "usuário novo por teste". O isolamento
 *     deixa de ser uma promessa e passa a ser uma propriedade do navegador.
 *
 *  2. O carregamento das tarefas passa por um endpoint deliberadamente lento.
 *     Isso dá à suíte um estado de carregamento real para esperar — e a chance
 *     de provar que a espera automática o resolve sem nenhum sleep.
 */
(function () {
  "use strict";

  const CHAVE_SESSAO = "e2e.sessao";
  const CHAVE_TAREFAS = "e2e.tarefas";

  const $ = (id) => document.getElementById(id);

  /* ------------------------------------------------------------- estado --*/

  let filtroAtual = "todas";
  let paginaAtual = 1;
  let totalPaginas = 1;

  const lerJSON = (chave) => {
    try {
      const bruto = localStorage.getItem(chave);
      return bruto === null ? null : JSON.parse(bruto);
    } catch (e) {
      return null;
    }
  };

  const gravarJSON = (chave, valor) => {
    try {
      localStorage.setItem(chave, JSON.stringify(valor));
    } catch (e) {
      /* modo privado / storage bloqueado: a aplicação segue funcionando em memória */
    }
  };

  const lerTarefas = () => lerJSON(CHAVE_TAREFAS) || [];
  const gravarTarefas = (tarefas) => gravarJSON(CHAVE_TAREFAS, tarefas);

  /* O atraso do endpoint de tarefas é repassado pela query da própria página,
     para que um teste possa torná-lo grande o bastante para ser inequívoco. */
  const atrasoConfigurado = () => {
    const valor = new URLSearchParams(location.search).get("atraso");
    return valor === null ? null : valor;
  };

  const mostrar = (elemento, visivel) => {
    if (visivel) {
      elemento.removeAttribute("hidden");
    } else {
      elemento.setAttribute("hidden", "");
    }
  };

  /* -------------------------------------------------------------- login --*/

  async function aoEnviarLogin(evento) {
    evento.preventDefault();
    const erro = $("erro-login");
    mostrar(erro, false);

    const usuario = $("usuario").value.trim();
    const senha = $("senha").value;

    if (!usuario || !senha) {
      erro.textContent = "Preencha usuário e senha.";
      mostrar(erro, true);
      return;
    }

    let resposta;
    try {
      resposta = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ usuario: usuario, senha: senha }),
      });
    } catch (e) {
      erro.textContent = "Não foi possível falar com o servidor.";
      mostrar(erro, true);
      return;
    }

    if (!resposta.ok) {
      let mensagem = "Usuário ou senha inválidos.";
      try {
        const corpo = await resposta.json();
        if (corpo && corpo.erro) mensagem = corpo.erro;
      } catch (e) { /* resposta sem JSON: mantém a mensagem padrão */ }
      erro.textContent = mensagem;
      mostrar(erro, true);
      return;
    }

    const dados = await resposta.json();
    gravarJSON(CHAVE_SESSAO, { usuario: dados.usuario, nome: dados.nome });
    abrirPainel();
  }

  function sair() {
    localStorage.removeItem(CHAVE_SESSAO);
    localStorage.removeItem(CHAVE_TAREFAS);
    mostrar($("tela-painel"), false);
    mostrar($("tela-login"), true);
    $("form-login").reset();
    mostrar($("erro-login"), false);
    $("usuario").focus();
  }

  /* -------------------------------------------------------------- abas ---*/

  const ABAS = [
    { aba: "aba-tarefas", painel: "painel-tarefas" },
    { aba: "aba-contato", painel: "painel-contato" },
    { aba: "aba-registros", painel: "painel-registros" },
  ];

  function selecionarAba(idAba) {
    ABAS.forEach((par) => {
      const ativa = par.aba === idAba;
      $(par.aba).setAttribute("aria-selected", ativa ? "true" : "false");
      mostrar($(par.painel), ativa);
    });
    if (idAba === "aba-registros") carregarRegistros(paginaAtual);
  }

  function aoTeclaNasAbas(evento) {
    if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
    const indice = ABAS.findIndex((p) => p.aba === document.activeElement.id);
    if (indice === -1) return;
    evento.preventDefault();
    const passo = evento.key === "ArrowRight" ? 1 : -1;
    const proxima = ABAS[(indice + passo + ABAS.length) % ABAS.length].aba;
    $(proxima).focus();
    selecionarAba(proxima);
  }

  /* ------------------------------------------------------------ tarefas --*/

  function renderizarTarefas() {
    const lista = $("lista-tarefas");
    const tarefas = lerTarefas();
    lista.textContent = "";

    const visiveis = tarefas.filter((t) => {
      if (filtroAtual === "pendentes") return !t.concluida;
      if (filtroAtual === "concluidas") return t.concluida;
      return true;
    });

    visiveis.forEach((tarefa) => {
      const item = document.createElement("li");
      item.className = tarefa.concluida ? "concluida" : "";

      const caixa = document.createElement("input");
      caixa.type = "checkbox";
      caixa.id = "tarefa-" + tarefa.id;
      caixa.checked = tarefa.concluida;
      caixa.addEventListener("change", () => alternarTarefa(tarefa.id));

      const rotulo = document.createElement("label");
      rotulo.setAttribute("for", caixa.id);
      rotulo.textContent = tarefa.titulo;

      const remover = document.createElement("button");
      remover.type = "button";
      remover.textContent = "Remover";
      /* Nome acessível único por tarefa: o teste pede o botão pelo que ele
         faz ("Remover Comprar pão"), não pela posição na lista. */
      remover.setAttribute("aria-label", "Remover " + tarefa.titulo);
      remover.addEventListener("click", () => removerTarefa(tarefa.id));

      item.appendChild(caixa);
      item.appendChild(rotulo);
      item.appendChild(remover);
      lista.appendChild(item);
    });

    mostrar($("lista-vazia"), visiveis.length === 0);

    const pendentes = tarefas.filter((t) => !t.concluida).length;
    $("contador").textContent =
      pendentes + " pendente" + (pendentes === 1 ? "" : "s") +
      " de " + tarefas.length;
  }

  function adicionarTarefa(titulo) {
    const erro = $("erro-tarefa");
    const limpo = titulo.trim();
    if (!limpo) {
      erro.textContent = "Escreva o que precisa ser feito.";
      mostrar(erro, true);
      return false;
    }
    mostrar(erro, false);
    const tarefas = lerTarefas();
    const proximoId = tarefas.reduce((maior, t) => Math.max(maior, t.id), 0) + 1;
    tarefas.push({ id: proximoId, titulo: limpo, concluida: false });
    gravarTarefas(tarefas);
    renderizarTarefas();
    return true;
  }

  function alternarTarefa(id) {
    const tarefas = lerTarefas().map((t) =>
      t.id === id ? { id: t.id, titulo: t.titulo, concluida: !t.concluida } : t
    );
    gravarTarefas(tarefas);
    renderizarTarefas();
  }

  function removerTarefa(id) {
    gravarTarefas(lerTarefas().filter((t) => t.id !== id));
    renderizarTarefas();
  }

  function aplicarFiltro(nome) {
    filtroAtual = nome;
    Array.prototype.forEach.call($("filtros").querySelectorAll("button"), (botao) => {
      botao.setAttribute("aria-pressed", botao.dataset.filtro === nome ? "true" : "false");
    });
    renderizarTarefas();
  }

  async function carregarTarefas() {
    mostrar($("falha-tarefas"), false);
    mostrar($("conteudo-tarefas"), false);
    mostrar($("carregando"), true);

    const guardadas = lerJSON(CHAVE_TAREFAS);
    if (guardadas !== null) {
      mostrar($("carregando"), false);
      mostrar($("conteudo-tarefas"), true);
      renderizarTarefas();
      return;
    }

    const atraso = atrasoConfigurado();
    const url = "/api/tarefas" + (atraso === null ? "" : "?atraso=" + encodeURIComponent(atraso));

    try {
      const resposta = await fetch(url);
      if (!resposta.ok) throw new Error("HTTP " + resposta.status);
      const dados = await resposta.json();
      gravarTarefas(dados.tarefas);
      mostrar($("carregando"), false);
      mostrar($("conteudo-tarefas"), true);
      renderizarTarefas();
    } catch (e) {
      mostrar($("carregando"), false);
      mostrar($("falha-tarefas"), true);
    }
  }

  /* ------------------------------------------------------------ contato --*/

  const CAMPOS_CONTATO = [
    { id: "c-nome", erro: "erro-nome", chave: "nome" },
    { id: "c-email", erro: "erro-email", chave: "email" },
    { id: "c-idade", erro: "erro-idade", chave: "idade" },
    { id: "c-mensagem", erro: "erro-mensagem", chave: "mensagem" },
  ];

  /* Espelha `validar_contato` em app/servidor.py. */
  function validarContato(dados) {
    const erros = {};
    if (dados.nome.trim().length < 3) {
      erros.nome = "Informe um nome com pelo menos 3 caracteres.";
    }
    const email = dados.email.trim();
    const partes = email.split("@");
    if (partes.length !== 2 || partes[0].length === 0 || partes[1].indexOf(".") === -1) {
      erros.email = "Informe um e-mail válido.";
    }
    const idade = Number(dados.idade);
    if (dados.idade.trim() === "" || !Number.isInteger(idade) || idade < 18 || idade > 120) {
      erros.idade = "A idade deve estar entre 18 e 120.";
    }
    if (dados.mensagem.trim().length < 10) {
      erros.mensagem = "A mensagem deve ter pelo menos 10 caracteres.";
    }
    return erros;
  }

  function pintarErrosContato(erros) {
    CAMPOS_CONTATO.forEach((campo) => {
      const alvo = $(campo.erro);
      const mensagem = erros[campo.chave];
      if (mensagem) {
        alvo.textContent = mensagem;
        mostrar(alvo, true);
        $(campo.id).setAttribute("aria-invalid", "true");
      } else {
        alvo.textContent = "";
        mostrar(alvo, false);
        $(campo.id).removeAttribute("aria-invalid");
      }
    });
  }

  async function aoEnviarContato(evento) {
    evento.preventDefault();
    mostrar($("sucesso-contato"), false);
    mostrar($("falha-contato"), false);

    const dados = {
      nome: $("c-nome").value,
      email: $("c-email").value,
      idade: $("c-idade").value,
      mensagem: $("c-mensagem").value,
    };

    const erros = validarContato(dados);
    pintarErrosContato(erros);
    if (Object.keys(erros).length > 0) return;

    try {
      const resposta = await fetch("/api/contato", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      });
      if (!resposta.ok) throw new Error("HTTP " + resposta.status);
      const corpo = await resposta.json();
      $("sucesso-contato").textContent = "Mensagem enviada. Protocolo " + corpo.protocolo + ".";
      mostrar($("sucesso-contato"), true);
      $("form-contato").reset();
    } catch (e) {
      $("falha-contato").textContent = "Não foi possível enviar agora. Tente novamente.";
      mostrar($("falha-contato"), true);
    }
  }

  /* ---------------------------------------------------------- registros --*/

  /* Habilita ou trava os botões de paginação.
   *
   * `travar` é usado enquanto uma requisição está no ar. Sem isso, três
   * cliques rápidos em "Próxima" leem `paginaAtual` antes de a resposta
   * anterior chegar e pedem a mesma página duas vezes — o usuário clica três
   * vezes e avança duas. Travar durante o voo elimina a leitura obsoleta, e de
   * quebra faz o Playwright serializar os cliques sozinho: a ação espera o
   * botão ficar acionável antes de disparar o evento.
   */
  function atualizarBotoesPaginacao(travar) {
    $("btn-anterior").disabled = travar || paginaAtual <= 1;
    $("btn-proxima").disabled = travar || paginaAtual >= totalPaginas;
  }

  async function carregarRegistros(pagina) {
    const corpo = $("corpo-registros");
    atualizarBotoesPaginacao(true);
    try {
      const resposta = await fetch("/api/registros?pagina=" + pagina);
      if (!resposta.ok) throw new Error("HTTP " + resposta.status);
      const dados = await resposta.json();

      paginaAtual = dados.pagina;
      totalPaginas = dados.total_paginas;
      corpo.textContent = "";
      dados.registros.forEach((registro) => {
        const linha = document.createElement("tr");
        [registro.id, registro.cliente, registro.cidade,
         "R$ " + registro.valor.toFixed(2).replace(".", ",")].forEach((valor) => {
          const celula = document.createElement("td");
          celula.textContent = String(valor);
          linha.appendChild(celula);
        });
        corpo.appendChild(linha);
      });

      $("indicador-pagina").textContent =
        "Página " + dados.pagina + " de " + dados.total_paginas;
      mostrar($("falha-registros"), false);
    } catch (e) {
      corpo.textContent = "";
      $("indicador-pagina").textContent = "";
      mostrar($("falha-registros"), true);
    } finally {
      /* Mesmo em caso de erro os botões voltam: travados para sempre, o
         usuário não teria como tentar de novo. */
      atualizarBotoesPaginacao(false);
    }
  }

  /* ------------------------------------------------------------- início --*/

  function abrirPainel() {
    const sessao = lerJSON(CHAVE_SESSAO);
    if (!sessao) return;
    $("usuario-logado").textContent = sessao.nome;
    mostrar($("tela-login"), false);
    mostrar($("tela-painel"), true);
    selecionarAba("aba-tarefas");
    carregarTarefas();
  }

  function iniciar() {
    $("form-login").addEventListener("submit", aoEnviarLogin);
    $("btn-sair").addEventListener("click", sair);

    ABAS.forEach((par) => {
      $(par.aba).addEventListener("click", () => selecionarAba(par.aba));
    });
    $("abas").addEventListener("keydown", aoTeclaNasAbas);

    $("form-tarefa").addEventListener("submit", (evento) => {
      evento.preventDefault();
      if (adicionarTarefa($("nova-tarefa").value)) {
        $("nova-tarefa").value = "";
      }
    });

    Array.prototype.forEach.call($("filtros").querySelectorAll("button"), (botao) => {
      botao.addEventListener("click", () => aplicarFiltro(botao.dataset.filtro));
    });

    $("btn-recarregar-tarefas").addEventListener("click", carregarTarefas);
    $("form-contato").addEventListener("submit", aoEnviarContato);
    $("btn-anterior").addEventListener("click", () => carregarRegistros(paginaAtual - 1));
    $("btn-proxima").addEventListener("click", () => carregarRegistros(paginaAtual + 1));

    if (lerJSON(CHAVE_SESSAO)) {
      abrirPainel();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
