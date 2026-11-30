(function () {
  // cuenta atrás de la próxima publicación
  document.querySelectorAll("[data-cuenta]").forEach(function (el) {
    var t = new Date(el.dataset.cuenta).getTime();
    function tick() {
      var s = Math.max(0, Math.floor((t - Date.now()) / 1000));
      var d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
      el.textContent = s === 0 ? "Publicándose ahora" : "Sale en " + (d ? d + " d " : "") + h + " h " + m + " min";
    }
    tick(); setInterval(tick, 30000);
  });
  // confirmaciones
  document.querySelectorAll("form[data-confirma]").forEach(function (f) {
    f.addEventListener("submit", function (e) { if (!confirm(f.dataset.confirma)) e.preventDefault(); });
  });
  // contador de caracteres
  document.querySelectorAll("textarea[data-contador]").forEach(function (t) {
    var out = t.closest("form").querySelector(".contador");
    function up() { out.textContent = t.value.length + " / 2200 caracteres"; }
    t.addEventListener("input", up); up();
  });
  // subir archivos arrastrando
  document.querySelectorAll("[data-soltar]").forEach(function (zona) {
    var input = zona.querySelector("input"), lista = zona.parentNode.querySelector(".elegidos");
    function pintar() {
      lista.innerHTML = "";
      Array.prototype.forEach.call(input.files, function (f) {
        var li = document.createElement("li");
        li.textContent = "📎 " + f.name + " (" + (f.size / 1048576).toFixed(1) + " MB)";
        lista.appendChild(li);
      });
    }
    input.addEventListener("change", pintar);
    ["dragenter", "dragover"].forEach(function (ev) { zona.addEventListener(ev, function (e) { e.preventDefault(); zona.classList.add("encima"); }); });
    ["dragleave", "drop"].forEach(function (ev) { zona.addEventListener(ev, function (e) { e.preventDefault(); zona.classList.remove("encima"); }); });
    zona.addEventListener("drop", function (e) { input.files = e.dataTransfer.files; pintar(); });
  });
  // pestañas
  document.querySelectorAll("[data-tabs]").forEach(function (tabs) {
    tabs.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        tabs.querySelectorAll("button").forEach(function (x) { x.classList.toggle("on", x === b); });
        document.querySelectorAll(".tab").forEach(function (t) { t.classList.toggle("on", t.id === "tab-" + b.dataset.tab); });
      });
    });
  });
  // filtro del banco de voz
  document.querySelectorAll("[data-filtro]").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("[data-filtro]").forEach(function (x) { x.classList.toggle("primario", x === b); });
      document.querySelectorAll(".voz").forEach(function (v) { v.style.display = b.dataset.filtro === "todas" || v.dataset.tipo === b.dataset.filtro ? "" : "none"; });
    });
  });
  // copiar dirección del conector
  document.querySelectorAll("[data-copiar]").forEach(function (b) {
    b.addEventListener("click", function () {
      var i = b.parentNode.querySelector("input"); i.select();
      (navigator.clipboard ? navigator.clipboard.writeText(i.value) : Promise.resolve(document.execCommand("copy"))).then(function () { b.textContent = "Copiada"; });
    });
  });
  // lista de cuentas a seguir: marcar como seguidas
  var csrf = (document.querySelector("input[name=csrf]") || {}).value || "";
  document.querySelectorAll("[data-seguir]").forEach(function (c) {
    c.addEventListener("change", function () {
      var fd = new FormData(); fd.append("url", c.dataset.seguir); fd.append("hecho", c.checked ? "1" : "0"); fd.append("csrf", csrf);
      fetch("/seguir/marcar", { method: "POST", body: fd, credentials: "same-origin" });
      c.closest("li").classList.toggle("hecho", c.checked);
    });
  });
})();
