// Store only navigation in history. Laboratory readings stay in the tab's notebook.
export function createNavigation(initialPage, showPage, manualStep) {
  const pages = { inicio: "exploracion", banco: "simulador", cuaderno: "cuaderno", guia: "guia" };
  const byId = (id) => document.getElementById(id);
  const main = byId("contenido");
  let host = window;
  try {
    if (window.parent.location.origin === location.origin) host = window.parent;
  } catch { /* A separately hosted component uses its own frame history. */ }

  const visit = Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-");
  function readRoute() {
    const slug = host.location.hash.slice(1);
    const page = Object.keys(pages).find((key) => pages[key] === slug);
    const saved = host.history.state?.franckHertz;
    if (page && saved?.visit === visit && saved.page === page) return saved;
    return { page: initialPage };
  }
  let route = readRoute();
  const controls = {};
  document.addEventListener("focusin", ({ target }) => {
    if (!target.id || target.matches("[data-go], [data-return]")) return;
    if (target.closest(".page, dialog")) controls[route.page] = target.id;
  });

  function write(method) {
    host.history[method]({ ...host.history.state, franckHertz: { ...route, visit } }, "", "#" + pages[route.page]);
  }
  function reveal(id) {
    const el = id && byId(id);
    if (!el) return false;
    const details = el.closest("details");
    if (details && el.tagName !== "SUMMARY") details.open = true;
    if (!el.getClientRects().length) return false;
    if (!el.matches("button, input, textarea, select, summary, [tabindex]")) el.tabIndex = -1;
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: "center", behavior: "instant" });
    return true;
  }
  function display() {
    showPage(route.page);
    byId("after-prediction").textContent = route.editPrediction ? "Volver al cuaderno" : "Poner a prueba mi predicción";
    const returnLabel = { banco: "Volver al simulador", cuaderno: "Volver al cuaderno", inicio: "Volver a exploración" };
    document.querySelectorAll("[data-return]").forEach((button) => {
      button.textContent = returnLabel[route.returnPage] || "Volver al simulador";
    });
    byId("modelo").querySelector("[data-model-return]").hidden = route.returnPage !== "banco";
    if (route.dialog && !byId("cal-dialog").open) byId("cal-dialog").showModal();
    if (reveal(route.anchor)) return;
    main.focus({ preventScroll: true });
    main.scrollTo(0, route.scroll || 0);
  }
  function go(page, anchor = null, options = {}) {
    const current = route.page;
    const dialog = byId("cal-dialog");
    const last = byId(controls[current]);
    const rect = last?.getBoundingClientRect();
    const viewport = main.getBoundingClientRect();
    const inView = rect && rect.bottom > viewport.top && rect.top < viewport.bottom;
    const returnAnchor = options.from || (inView ? last.id : null);
    route = { ...route, anchor: returnAnchor, scroll: main.scrollTop, dialog: dialog.open };
    write("replaceState");
    if (dialog.open) dialog.close();
    route = { page, anchor, returnPage: current, editPrediction: options.editPrediction };
    write("pushState");
    display();
  }
  function back() {
    if (route.returnPage) host.history.back();
    else go("banco");
  }
  document.addEventListener("click", (event) => {
    const el = event.target.closest("[data-go], [data-return]");
    if (!el) return;
    if (el.hasAttribute("data-return") ||
        (el.id === "after-prediction" && route.editPrediction)) return back();
    if (el.id === "after-prediction" && !byId("prediction").value.trim()) {
      byId("prediction").focus();
      byId("prediction").reportValidity();
      return;
    }
    const id = el.dataset.go;
    if (id === "historia" || id === "hipotesis")
      return go("inicio", id === "hipotesis" ? "prediction" : id,
        { from: el.id, editPrediction: el.id === "edit-prediction" });
    if (el.dataset.manual) {
      const [topic, control] = manualStep(controls.banco, el.dataset.manual);
      return go("guia", "help-" + topic, { from: control });
    }
    if (el.dataset.anchor) return go(id, el.dataset.anchor);
    if (id === route.page) {
      route.anchor = null;
      route.scroll = 0;
      write("replaceState");
      display();
      return;
    }
    go(id);
  });
  function onPop() {
    if (byId("cal-dialog").open) byId("cal-dialog").close();
    route = readRoute();
    display();
  }
  host.addEventListener("popstate", onPop);
  window.addEventListener("pagehide", () => host.removeEventListener("popstate", onPop), { once: true });
  write("replaceState");
  display();
  return { go, reveal, restart() {
    route = { page: initialPage };
    write("replaceState");
    host.location.reload();
  }, guideReady() { if (route.page === "guia") reveal(route.anchor); } };
}
