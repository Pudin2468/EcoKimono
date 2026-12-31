// EcoKimono - comportamentos da página (só o que o HTML não faz sozinho)

// 1) Filtro da lista de kimonos -------------------------------------------
const filtros = document.querySelector(".filtros");
if (filtros) {
  const botoes = filtros.querySelectorAll("[data-filtro]");        // os botões de filtro
  const linhas = document.querySelectorAll(".etiquetas [data-status]"); // cada kimono da lista
  const semResultado = document.getElementById("sem-resultado");   // aviso de lista vazia

  function aplicar(situacao) {
    let visiveis = 0;
    linhas.forEach((linha) => {
      // esconde a linha se o filtro não for "todos" e o status for diferente
      const esconder = situacao !== "todos" && linha.dataset.status !== situacao;
      linha.hidden = esconder;
      if (!esconder) visiveis += 1;
    });
    botoes.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filtro === situacao)));
    semResultado.hidden = visiveis > 0;
  }

  botoes.forEach((b) => b.addEventListener("click", () => aplicar(b.dataset.filtro)));
  filtros.hidden = false;       // com JavaScript funcionando, os filtros aparecem
  aplicar("DISPONIVEL");        // começa mostrando só o que dá para pedir
}

// 2) Janela de confirmação ------------------------------------------------
const dialogo = document.getElementById("confirmacao");
if (dialogo && typeof dialogo.showModal === "function") {
  let formulario = null;        // o formulário que está esperando a confirmação

  document.querySelectorAll("form[data-confirmar]").forEach((form) => {
    form.addEventListener("submit", (evento) => {
      if (form.dataset.confirmado === "sim") return;   // já confirmado: deixa enviar
      evento.preventDefault();                         // para o envio e pergunta antes
      formulario = form;
      dialogo.querySelector("[data-titulo]").textContent = form.dataset.titulo;
      dialogo.querySelector("[data-texto]").textContent = form.dataset.confirmar;
      dialogo.querySelector("[data-sim]").textContent = form.dataset.sim;
      dialogo.querySelector("[data-nao]").textContent = form.dataset.nao;
      dialogo.showModal();
    });
  });

  dialogo.querySelector("[data-nao]").addEventListener("click", () => dialogo.close());

  function enviarConfirmado(form) {
    form.dataset.confirmado = "sim";
    if (form.requestSubmit) form.requestSubmit();
    else form.submit();
  }

  dialogo.querySelector("[data-sim]").addEventListener("click", () => {
    dialogo.close();
    const form = formulario;
    if (!("localizacao" in form.dataset)) return enviarConfirmado(form);

    // Confirmar entrega: antes de enviar, pega a localização do aparelho (o navegador pergunta à pessoa).
    // O servidor é quem decide se está dentro da instituição; aqui só levamos os números.
    const aviso = form.querySelector(".aviso-local");
    const mostrar = (texto) => { if (aviso) { aviso.textContent = texto; aviso.hidden = false; } };
    if (aviso) aviso.hidden = true;
    if (!navigator.geolocation) return mostrar("Este navegador não informa a localização. Abra o site no Chrome ou no Safari.");

    let resolvido = false;          // só a primeira resposta vale (a vigia e os pedidos podem chegar fora de ordem)
    const terminar = (texto) => { if (resolvido) return; resolvido = true; clearTimeout(vigia); mostrar(texto); };
    const enviar = (pos) => {
      if (resolvido) return;
      resolvido = true; clearTimeout(vigia);
      form.elements.lat.value = pos.coords.latitude;
      form.elements.lng.value = pos.coords.longitude;
      form.elements.precisao.value = pos.coords.accuracy;
      enviarConfirmado(form);
    };
    const MSG_FALHA = "Não foi possível descobrir a sua localização. Ligue o GPS (localização precisa), saia de dentro de paredes grossas e toque em Confirmar entrega de novo.";
    const falhou = (erro) => terminar(erro && erro.code === 1
      ? "Sem permissão de localização. Permita o acesso à localização nas configurações do navegador e tente de novo."
      : MSG_FALHA);

    // Vigia: alguns navegadores (principalmente dentro de apps como WhatsApp/Instagram) nunca respondem.
    // Depois de 30 s a tela destrava com um recado, em vez de ficar "conferindo" para sempre.
    const vigia = setTimeout(() => terminar(MSG_FALHA + " Se abriu o site por dentro de outro app, abra no Chrome ou no Safari."), 30000);
    mostrar("Conferindo a sua localização... Se o navegador perguntar, toque em Permitir. Pode levar alguns segundos.");

    // 1ª tentativa: rápida (Wi-Fi/antena). Se vier imprecisa ou falhar por tempo, 2ª tentativa com GPS.
    navigator.geolocation.getCurrentPosition((pos) => {
      if (pos.coords.accuracy <= 300) return enviar(pos);
      navigator.geolocation.getCurrentPosition(enviar, falhou, { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 });
    }, (erro) => {
      if (erro && erro.code === 1) return falhou(erro);               // negou: não adianta insistir
      navigator.geolocation.getCurrentPosition(enviar, falhou, { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 });
    }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 15000 });
  });
}

// 3) Pop-up "faça login" ----------------------------------------------------
// Botões como "Pedir" têm o atributo data-login e um href que já leva ao /login.
// Com JavaScript, em vez de ir direto, mostramos o aviso primeiro.
const popupLogin = document.getElementById("pede-login");
if (popupLogin && typeof popupLogin.showModal === "function") {
  const irLogin = popupLogin.querySelector("[data-ir-login]");

  document.querySelectorAll("[data-login]").forEach((botao) => {
    botao.addEventListener("click", (evento) => {
      evento.preventDefault();                          // não vai direto para o login
      irLogin.setAttribute("href", botao.getAttribute("href"));  // o botão do pop-up leva ao mesmo lugar
      popupLogin.showModal();
    });
  });

  popupLogin.querySelector("[data-fechar]").addEventListener("click", () => popupLogin.close());
}

// 4) Prévia da foto escolhida no formulário de doação
const campoFoto = document.getElementById("foto");
const previa = document.getElementById("previa-foto");
if (campoFoto && previa) {
  campoFoto.addEventListener("change", () => {
    const arquivo = campoFoto.files[0];
    if (arquivo && arquivo.type.startsWith("image/")) {
      previa.src = URL.createObjectURL(arquivo);   // mostra a foto sem enviar nada ainda
      previa.hidden = false;
    } else {
      previa.hidden = true;
    }
  });
}

// 4b) Calculadora do guia de tamanhos (/guia-de-tamanhos).
// A tabela vem das linhas da própria página (data-*), que vêm de src/regras/tamanhos.py: uma fonte só.
// A conta é feita aqui no navegador: altura e peso NÃO são enviados ao servidor.
// Fica antes do item 5 de propósito: o envio é cancelado aqui, então o item 5 não desabilita o botão.
const guia = document.querySelector("[data-guia]");
if (guia) {
  const linhasGuia = [...document.querySelectorAll(".tabela-tamanhos [data-tamanho]")];
  const tabelaGuia = linhasGuia.map((linha) => ({
    linha,
    tamanho: linha.dataset.tamanho,
    altMax: Number(linha.dataset.altMax),
    pesoMax: Number(linha.dataset.pesoMax),
    disponiveis: Number(linha.dataset.disponiveis),
  }));
  const erroGuia = guia.querySelector("[data-guia-erro]");
  const resultadoGuia = guia.querySelector("[data-guia-resultado]");

  // primeiro tamanho cujo máximo comporta o valor (acima do maior: o maior)
  const indice = (valor, campo) => {
    const i = tabelaGuia.findIndex((t) => valor <= t[campo]);
    return i === -1 ? tabelaGuia.length - 1 : i;
  };
  const numero = (campo) => Number(String(guia.elements[campo].value).replace(",", "."));

  function calcular() {
    const altura = numero("altura");
    const peso = numero("peso");
    const campoAltura = guia.elements.altura, campoPeso = guia.elements.peso;
    const alturaOk = altura >= 80 && altura <= 220;
    const pesoOk = peso >= 10 && peso <= 150;
    campoAltura.setAttribute("aria-invalid", String(!alturaOk));
    campoPeso.setAttribute("aria-invalid", String(!pesoOk));
    if (!alturaOk || !pesoOk) {
      erroGuia.textContent = !alturaOk
        ? "Informe a altura em centímetros, entre 80 e 220 (ex.: 128)."
        : "Informe o peso em quilos, entre 10 e 150 (ex.: 27).";
      erroGuia.hidden = false;
      resultadoGuia.hidden = true;
      (!alturaOk ? campoAltura : campoPeso).focus();
      return;
    }
    erroGuia.hidden = true;

    const pelaAltura = indice(altura, "altMax");
    const peloPeso = indice(peso, "pesoMax");
    const escolhido = tabelaGuia[Math.max(pelaAltura, peloPeso)];   // vale o maior dos dois

    let texto = pelaAltura === peloPeso
      ? `Altura e peso combinam com o ${escolhido.tamanho}.`
      : `Pela altura seria ${tabelaGuia[pelaAltura].tamanho} e pelo peso ${tabelaGuia[peloPeso].tamanho}. Ficamos com o maior, para não ficar curto nem apertado.`;
    if (altura > tabelaGuia[tabelaGuia.length - 1].altMax || peso > tabelaGuia[tabelaGuia.length - 1].pesoMax)
      texto += " As medidas passam do maior tamanho da tabela: prove antes de pedir.";
    texto += escolhido.disponiveis
      ? ` Há ${escolhido.disponiveis} ${escolhido.disponiveis === 1 ? "kimono disponível" : "kimonos disponíveis"} neste tamanho agora.`
      : " Nenhum kimono disponível neste tamanho agora.";

    guia.querySelector("[data-guia-tamanho]").textContent = escolhido.tamanho;
    guia.querySelector("[data-guia-texto]").textContent = texto;
    const link = guia.querySelector("[data-guia-link]");
    link.href = escolhido.disponiveis ? "/kimonos?tamanho=" + escolhido.tamanho : "/kimonos";
    link.textContent = escolhido.disponiveis ? `Ver kimonos ${escolhido.tamanho}` : "Ver todos os kimonos";
    resultadoGuia.hidden = false;

    // destaca a linha na tabela
    tabelaGuia.forEach((t) => t.linha.classList.toggle("linha-recomendada", t === escolhido));
  }

  guia.addEventListener("submit", (evento) => {
    evento.preventDefault();          // nada vai para o servidor
    calcular();
  });
  guia.hidden = false;                // com JavaScript funcionando, a calculadora aparece
}

// 5) Botão desabilitado depois do clique em "enviar".
// É só conforto (evita o clique duplo sem querer). A proteção de verdade está no servidor e no banco.
document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", (evento) => {
    if (evento.defaultPrevented) return;   // o pop-up de confirmação segurou o envio: ainda não enviou
    form.querySelectorAll('button[type="submit"]').forEach((botao) => {
      botao.disabled = true;
      botao.setAttribute("aria-busy", "true");
    });
  });
});

// Se a pessoa voltar pela seta do navegador, os botões e a confirmação voltam ao normal
window.addEventListener("pageshow", (evento) => {
  if (!evento.persisted) return;
  document.querySelectorAll("form").forEach((form) => {
    delete form.dataset.confirmado;
    form.querySelectorAll('button[type="submit"]').forEach((botao) => {
      botao.disabled = false;
      botao.removeAttribute("aria-busy");
    });
  });
});

// 6) Aba lateral da conta (as 3 listras do cabeçalho)
const abaConta = document.getElementById("aba-conta");
const botaoConta = document.querySelector("[data-abrir-conta]");
if (abaConta && botaoConta && typeof abaConta.showModal === "function") {
  botaoConta.addEventListener("click", () => abaConta.showModal());
  abaConta.querySelector("[data-fechar-conta]").addEventListener("click", () => abaConta.close());
  // clicar no fundo escurecido (fora da aba) também fecha
  abaConta.addEventListener("click", (evento) => { if (evento.target === abaConta) abaConta.close(); });
}

// 7) Máscara do telefone: enquanto a pessoa digita, vira (11) 91234-5678 (ou (11) 1234-5678 se for fixo).
// É só conforto: o servidor confere o telefone de novo e guarda só os números.
function formatarTelefone(texto) {
  let numeros = texto.replace(/\D/g, "");
  if (numeros.length > 11 && numeros.startsWith("55")) numeros = numeros.slice(2);   // colou com +55
  numeros = numeros.slice(0, 11);
  if (numeros.length === 0) return "";
  if (numeros.length <= 2) return "(" + numeros;
  const meio = numeros.length === 11 ? 7 : 6;                 // celular: 5 dígitos antes do hífen; fixo: 4
  const ddd = "(" + numeros.slice(0, 2) + ") ";
  if (numeros.length <= meio) return ddd + numeros.slice(2);
  return ddd + numeros.slice(2, meio) + "-" + numeros.slice(meio);
}

document.querySelectorAll("[data-mascara-telefone]").forEach((campo) => {
  campo.addEventListener("input", () => {
    // guarda quantos dígitos havia antes do cursor, para o cursor não pular se editar no meio
    const antes = campo.value.slice(0, campo.selectionStart).replace(/\D/g, "").length;
    campo.value = formatarTelefone(campo.value);
    let posicao = 0, vistos = 0;
    while (posicao < campo.value.length && vistos < antes) {
      if (/\d/.test(campo.value[posicao])) vistos += 1;
      posicao += 1;
    }
    campo.setSelectionRange(posicao, posicao);
  });
  campo.value = formatarTelefone(campo.value);                // valor que já veio preenchido (erro no envio)
});

// 8) Página inicial: cabeçalho transparente sobre a capa, índice das seções e entrada das seções.
// Tudo é só aparência: sem JavaScript a página funciona igual (cabeçalho sólido, tudo visível).
const topo = document.querySelector("[data-topo]");
const capa = document.getElementById("capa");
if (topo && capa) {
  const atualizarTopo = () => {
    topo.classList.toggle("sobre-capa", capa.getBoundingClientRect().bottom > topo.offsetHeight);
    topo.classList.toggle("rolou", window.scrollY > 10);     // fundo translúcido assim que a página rola
  };
  atualizarTopo();
  window.addEventListener("scroll", atualizarTopo, { passive: true });
  window.addEventListener("resize", atualizarTopo);
}

if ("IntersectionObserver" in window) {
  // índice à direita: sublinha a seção que está no meio da tela
  const linksIndice = document.querySelectorAll(".indice a");
  if (linksIndice.length) {
    const observadorIndice = new IntersectionObserver((entradas) => {
      entradas.forEach((entrada) => {
        if (!entrada.isIntersecting) return;
        linksIndice.forEach((link) => {
          const ativo = link.getAttribute("href") === "#" + entrada.target.id;
          link.classList.toggle("ativo", ativo);
          if (ativo) link.setAttribute("aria-current", "true"); else link.removeAttribute("aria-current");
        });
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    linksIndice.forEach((link) => {
      const secao = document.querySelector(link.getAttribute("href"));
      if (secao) observadorIndice.observe(secao);
    });
  }

  // seções que sobem suavemente quando entram na tela (quem prefere menos movimento vê tudo parado)
  const revelar = document.querySelectorAll(".revelar");
  if (revelar.length && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.documentElement.classList.add("js-revelar");
    const observadorRevelar = new IntersectionObserver((entradas) => {
      entradas.forEach((entrada) => {
        if (!entrada.isIntersecting) return;
        entrada.target.classList.add("visivel");
        observadorRevelar.unobserve(entrada.target);
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    revelar.forEach((el) => observadorRevelar.observe(el));
  }
}
