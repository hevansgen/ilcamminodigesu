/* Il Cammino di Gesù — piccoli comportamenti della pagina. Il sito funziona anche senza. */
(function () {
  "use strict";
  var doc = document.documentElement;
  var corpo = document.body;
  var calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Intestazione: piena quando si scorre, nascosta scendendo, di nuovo visibile risalendo. */
  var ultimo = window.scrollY;
  var barra = document.querySelector(".avanzamento span");
  var lettura = document.querySelector("[data-lettura]");
  var inAttesa = false;

  function aggiorna() {
    inAttesa = false;
    var y = window.scrollY;
    corpo.classList.toggle("scorrendo", y > 40);
    if (!corpo.classList.contains("menu-aperto")) {
      var scende = y > ultimo + 4, sale = y < ultimo - 4;
      if (scende && y > 320) corpo.classList.add("testata--nascosta");
      else if (sale || y < 120) corpo.classList.remove("testata--nascosta");
    }
    ultimo = y;

    if (barra && lettura) {
      var r = lettura.getBoundingClientRect();
      var tot = r.height - window.innerHeight * 0.6;
      var p = Math.min(1, Math.max(0, (window.innerHeight * 0.4 - r.top) / tot));
      barra.style.transform = "scaleX(" + p + ")";
    }
  }
  window.addEventListener("scroll", function () {
    if (!inAttesa) { inAttesa = true; requestAnimationFrame(aggiorna); }
  }, { passive: true });
  aggiorna();

  /* Menu a tutto schermo sul telefono. */
  var apri = document.querySelector(".testata__apri");
  var pannello = document.getElementById("pannello");
  function menu(aperto) {
    corpo.classList.toggle("menu-aperto", aperto);
    apri.setAttribute("aria-expanded", aperto ? "true" : "false");
    apri.setAttribute("aria-label", aperto ? "Chiudi il menu" : "Apri il menu");
    pannello.setAttribute("aria-hidden", aperto ? "false" : "true");
    if (aperto) { corpo.classList.remove("testata--nascosta"); var a = pannello.querySelector("a"); if (a) a.focus(); }
  }
  if (apri && pannello) {
    apri.addEventListener("click", function () { menu(!corpo.classList.contains("menu-aperto")); });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && corpo.classList.contains("menu-aperto")) { menu(false); apri.focus(); }
    });
    window.addEventListener("resize", function () { if (window.innerWidth >= 1000) menu(false); });
  }

  /* Elementi che compaiono piano entrando nello schermo. */
  var svela = document.querySelectorAll("[data-svela]");
  if (!("IntersectionObserver" in window) || calmo) {
    svela.forEach(function (el) { el.classList.add("visibile"); });
  } else {
    var oss = new IntersectionObserver(function (voci) {
      voci.forEach(function (v) {
        if (v.isIntersecting) { v.target.classList.add("visibile"); oss.unobserve(v.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    svela.forEach(function (el) { oss.observe(el); });
  }

  /* Il menu «Guarda il video» si chiude toccando fuori. */
  document.addEventListener("click", function (ev) {
    document.querySelectorAll("details.scelta[open]").forEach(function (d) {
      if (!d.contains(ev.target)) d.removeAttribute("open");
    });
  });

  /* Binario dei giorni scorsi: frecce avanti e indietro. */
  document.querySelectorAll("[data-binario]").forEach(function (guscio) {
    var bin = guscio.querySelector(".binario");
    var prec = guscio.querySelector("[data-prec]");
    var succ = guscio.querySelector("[data-succ]");
    if (!bin || !prec || !succ) return;
    function passo() { var li = bin.querySelector("li"); return li ? li.getBoundingClientRect().width * 2 : 300; }
    function stato() {
      prec.disabled = bin.scrollLeft < 8;
      succ.disabled = bin.scrollLeft + bin.clientWidth > bin.scrollWidth - 8;
    }
    prec.addEventListener("click", function () { bin.scrollBy({ left: -passo(), behavior: calmo ? "auto" : "smooth" }); });
    succ.addEventListener("click", function () { bin.scrollBy({ left: passo(), behavior: calmo ? "auto" : "smooth" }); });
    bin.addEventListener("scroll", stato, { passive: true });
    window.addEventListener("resize", stato);
    stato();
  });

  /* Condividi: sul telefono il menu del sistema, altrove WhatsApp. Copia il collegamento. */
  document.querySelectorAll("[data-condividi]").forEach(function (a) {
    if (!navigator.share) return;
    a.addEventListener("click", function (ev) {
      ev.preventDefault();
      navigator.share({ title: a.dataset.titolo, text: a.dataset.titolo, url: a.dataset.url }).catch(function () {});
    });
  });
  document.querySelectorAll("[data-copia]").forEach(function (b) {
    var etichetta = b.querySelector("span");
    var testo = etichetta ? etichetta.textContent : "";
    b.addEventListener("click", function () {
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(b.dataset.copia).then(function () {
        if (etichetta) etichetta.textContent = "Collegamento copiato";
        setTimeout(function () { if (etichetta) etichetta.textContent = testo; }, 2200);
      });
    });
  });
})();
