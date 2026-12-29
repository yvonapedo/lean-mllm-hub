(function () {
  "use strict";
  const { papers, topics, views, updated } = window.HUB;
  const $ = (id) => document.getElementById(id);
  const PAGE = 12;
  const topicOf = Object.fromEntries(topics.map((t) => [t.id, t]));
  const nice = (text) => text.replace(/--/g, "–");
  const cutoff = new Date(new Date(updated) - 30 * 864e5).toISOString().slice(0, 10);

  papers.forEach((p) => {
    p.family = topicOf[p.topic].family;
    p.text = fold([p.name, p.title, p.authors.join(" "), p.arxiv, p.id, p.venue, p.abstract].join(" "));
    p.link = p.arxiv ? "https://arxiv.org/abs/" + p.arxiv : p.url || (p.doi ? "https://doi.org/" + p.doi
      : "https://scholar.google.com/scholar?q=" + encodeURIComponent(p.title));
  });

  function fold(text) { return text.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }

  const collections = [
    { id: "all", name: "Everything", note: "", test: () => true },
    { id: "pruning", name: "Prune a large model", note: "", test: (p) => p.family === "pruning" },
    { id: "compact", name: "Train a compact one", note: "", test: (p) => p.family === "compact" },
    { id: "new", name: "New arrivals", note: " in the last 30 days", test: (p) => p.date >= cutoff },
  ];

  const defaults = { set: "all", view: "Topic", q: "", year: "", source: "", code: "" };
  const state = Object.assign({}, defaults, Object.fromEntries(new URLSearchParams(location.search)));
  if (!collections.some((c) => c.id === state.set)) state.set = "all";
  if (state.view !== "Topic" && !views.some((v) => v.name === state.view)) state.view = "Topic";
  const expanded = new Set();

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else if (v !== "" && v != null) node.setAttribute(k, v);
    });
    node.append(...children.filter((c) => c != null && c !== ""));
    return node;
  }

  function matches() {
    const words = fold(state.q).split(/\s+/).filter(Boolean);
    const inSet = collections.find((c) => c.id === state.set).test;
    return papers.filter((p) => inSet(p) && (!state.year || p.date.startsWith(state.year)) &&
      (!state.source || p.source === state.source) && (!state.code || p.code) && words.every((w) => p.text.includes(w)));
  }

  function groups(found) {
    if (state.view === "Topic") {
      return topics.map((t) => ({ name: t.name, note: t.question, family: t.family, items: found.filter((p) => p.topic === t.id) }));
    }
    const view = views.find((v) => v.name === state.view);
    const pool = found.filter((p) => p.family === view.family || p.labels[view.name]);
    return view.categories.map((c) => ({ name: nice(c), family: view.family, items: pool.filter((p) => (p.labels[view.name] || []).includes(c)) }))
      .concat({ name: "Not placed yet", note: "The abstract does not say, or nobody has read these papers for this question yet.",
        family: view.family, items: pool.filter((p) => !(p.labels[view.name] || []).length) });
  }

  function bibtex(p) {
    const key = p.source === "survey" ? p.id
      : fold(p.authors[0] || "anon").split(" ").pop().replace(/[^a-z]/g, "") + p.date.slice(0, 4) + "_" + p.arxiv.replace(/\W/g, "");
    const fields = [["title", "{" + p.title + "}"], ["author", p.authors.join(" and ")], ["year", p.date.slice(0, 4)]];
    if (p.arxiv) fields.push(["eprint", p.arxiv], ["archivePrefix", "arXiv"]);
    if (p.doi) fields.push(["doi", p.doi]);
    fields.push(["url", p.link]);
    if (p.venue) fields.push(["note", p.venue]);
    return "@misc{" + key + ",\n" + fields.map(([k, v]) => "  " + k + " = {" + v.replace(/([^\\]|^)([&%#])/g, k === "url" ? "$1$2" : "$1\\$2") + "}").join(",\n") + "\n}";
  }

  function toast(text) {
    $("toast").textContent = text;
    $("toast").classList.add("on");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => $("toast").classList.remove("on"), 2200);
  }

  function download(text, name) {
    const url = URL.createObjectURL(new Blob([text], { type: "application/x-bibtex" }));
    el("a", { href: url, download: name }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function cite(p) {
    const text = bibtex(p);
    const save = () => { download(text, p.id.replace(/\W/g, "_") + ".bib"); toast("BibTeX downloaded"); };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => toast("BibTeX copied"), save);
    else save();
  }

  function card(p) {
    const showName = p.name && !fold(p.title).includes(fold(p.name));
    const month = p.date.length > 4 ? new Date(p.date).toLocaleDateString("en", { month: "short", year: "numeric", timeZone: "UTC" }) : p.date;
    const authors = p.authors.length > 4 ? p.authors.slice(0, 3).join(", ") + " and " + (p.authors.length - 3) + " more" : p.authors.join(", ");
    const abstract = el("p", { class: "abstract", hidden: "hidden" }, p.abstract);
    const toggle = p.abstract && el("button", { type: "button", "aria-expanded": "false", onclick: () => {
      abstract.hidden = !abstract.hidden;
      toggle.setAttribute("aria-expanded", String(!abstract.hidden));
    } }, "Abstract");
    const tags = Object.entries(p.labels).flatMap(([view, cats]) => cats.map((c) => el("span", {
      class: "tag" + (p.provisional.includes(view) ? " maybe" : ""),
      title: nice(view) + (p.provisional.includes(view) ? ". Not checked against the full paper" : ""),
    }, nice(c))));
    return el("li", { class: "paper " + p.family },
      el("div", { class: "head" },
        el("h3", null, el("a", { href: p.link, target: "_blank", rel: "noopener" }, showName ? el("span", { class: "method" }, p.name + ": ") : null, p.title)),
        el("time", { datetime: p.date }, month)),
      el("p", { class: "authors", title: p.authors.join(", ") }, authors),
      p.summary ? el("p", { class: "summary" }, p.summary) : null,
      el("div", { class: "acts" },
        el("a", { href: p.link, target: "_blank", rel: "noopener" }, p.arxiv ? "arXiv" : "Paper"),
        p.code ? el("a", { href: p.code, target: "_blank", rel: "noopener" }, "Code") : null,
        el("button", { type: "button", onclick: () => cite(p) }, "Cite"),
        toggle || null,
        p.venue ? el("span", { class: "venue" }, p.venue) : null,
        p.source === "auto" ? el("span", { class: "auto" }, "Added automatically") : null),
      tags.length ? el("div", { class: "tags" }, ...tags) : null,
      p.abstract ? abstract : null);
  }

  function section(group, index) {
    const id = state.view + "/" + group.name;
    const shown = expanded.has(id) ? group.items : group.items.slice(0, PAGE);
    const list = el("ul", null, ...shown.map(card));
    const node = el("section", { class: "group " + group.family, id: "g" + index },
      el("h2", null, group.name, el("span", null, count(group.items.length))),
      group.note ? el("p", { class: "question" }, group.note) : null, list);
    if (shown.length < group.items.length) {
      const more = el("button", { type: "button", class: "more", onclick: () => {
        expanded.add(id);
        const rest = group.items.slice(PAGE).map(card);
        list.append(...rest);
        more.remove();
        rest[0].querySelector("a").focus();
      } }, "Show all " + group.items.length);
      node.append(more);
    }
    return node;
  }

  function count(n) { return n + (n === 1 ? " paper" : " papers"); }

  function render() {
    const found = matches();
    const shown = groups(found).filter((g) => g.items.length);
    const visible = new Set(shown.flatMap((g) => g.items));
    $("list").replaceChildren(...(shown.length ? shown.map(section)
      : [el("p", { class: "empty" }, "No papers match. Try fewer words, or reset the filters.")]));
    $("categories").replaceChildren(...shown.map((g, i) => el("a", { href: "#g" + i }, g.name, el("span", null, String(g.items.length)))));
    $("count").textContent = count(visible.size);
    document.querySelectorAll("#collections button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.set === state.set)));
    const params = new URLSearchParams(Object.entries(state).filter(([k, v]) => k in defaults && v !== defaults[k]));
    try { history.replaceState(null, "", params.size || String(params) ? "?" + params : location.pathname); } catch (e) { /* file:// */ }
    render.visible = papers.filter((p) => visible.has(p));
  }

  function syncControls() {
    $("search").value = state.q;
    $("view").value = state.view;
    $("year").value = state.year;
    $("source").value = state.source;
    $("code").checked = Boolean(state.code);
  }

  $("collections").append(...collections.map((c) => el("button", { type: "button", class: c.id, "data-set": c.id, onclick: () => {
    state.set = c.id;
    const view = views.find((v) => v.name === state.view);
    if (view && (c.id === "pruning" || c.id === "compact") && view.family !== c.id) state.view = "Topic";
    syncControls();
    render();
  } }, el("strong", null, c.name), el("span", null, count(papers.filter(c.test).length) + c.note))));

  $("view").append(el("option", { value: "Topic" }, "Topic"), ...[["pruning", "Token pruning"], ["compact", "Compact models"]].map(([family, name]) =>
    el("optgroup", { label: name }, ...views.filter((v) => v.family === family).map((v) => el("option", { value: v.name }, nice(v.name))))));
  $("year").append(...[...new Set(papers.map((p) => p.date.slice(0, 4)))].sort().reverse().map((y) => el("option", { value: y }, y)));

  let typing;
  $("search").addEventListener("input", (e) => { state.q = e.target.value; clearTimeout(typing); typing = setTimeout(render, 120); });
  $("view").addEventListener("change", (e) => {
    state.view = e.target.value;
    const view = views.find((v) => v.name === state.view);
    if (view && ["pruning", "compact"].includes(state.set) && view.family !== state.set) state.set = view.family;
    render();
  });
  $("year").addEventListener("change", (e) => { state.year = e.target.value; render(); });
  $("source").addEventListener("change", (e) => { state.source = e.target.value; render(); });
  $("code").addEventListener("change", (e) => { state.code = e.target.checked ? "1" : ""; render(); });
  $("reset").addEventListener("click", () => { Object.assign(state, defaults); syncControls(); render(); });
  $("export").addEventListener("click", () => {
    download(render.visible.map(bibtex).join("\n\n") + "\n", "lean-mllm-hub.bib");
    toast(count(render.visible.length) + " exported");
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); $("search").focus(); }
  });

  const root = document.documentElement;
  const nameTheme = () => { $("theme").textContent = root.dataset.theme === "dark" ? "Light" : "Dark"; };
  $("theme").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) { /* private mode */ }
    nameTheme();
  });
  nameTheme();

  /* Toy pruning demo: farthest-point selection over patch colour and position. */
  const N = 24, scene = [];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const far = 13 + 2.6 * Math.sin(x / 3.4), near = 17.5 + 1.8 * Math.sin(x / 4.6 + 2);
    let c = [150 + y * 5, 190 + y * 2.5, 232 - y];
    if (Math.hypot(x - 17.5, y - 5.5) < 3.1) c = [250, 196, 84];
    if (y >= far) c = [92, 128 - y, 150];
    if (y >= near) c = [58 + (y - near) * 6, 118 - (y - near) * 4, 84];
    if (x >= 5 && x <= 9 && y >= 14 && y <= 18) c = [232, 222, 206];
    if (y >= 11 && y < 14 && Math.abs(x - 7) <= y - 10.5) c = [184, 74, 48];
    if (x === 7 && y >= 16 && y <= 18) c = [92, 58, 44];
    scene.push({ x, y, c });
  }
  const gap = (a, b) => Math.hypot(...a.c.map((v, i) => (v - b.c[i]) / 60), (a.x - b.x) / 9, (a.y - b.y) / 9);
  const order = [0], nearest = scene.map((s) => gap(s, scene[0]));
  while (order.length < scene.length) {
    nearest[order[order.length - 1]] = -1;
    const next = nearest.indexOf(Math.max(...nearest));
    order.push(next);
    scene.forEach((s, i) => { if (nearest[i] >= 0) nearest[i] = Math.min(nearest[i], gap(s, scene[next])); });
  }
  function draw(keep) {
    const ctx = $("toy").getContext("2d"), size = 528 / N, kept = new Set(order.slice(0, keep));
    ctx.clearRect(0, 0, 528, 528);
    scene.forEach((s, i) => {
      ctx.globalAlpha = kept.has(i) ? 1 : 0.13;
      ctx.fillStyle = "rgb(" + s.c.map(Math.round).join(",") + ")";
      ctx.fillRect(s.x * size + 1, s.y * size + 1, size - 2, size - 2);
    });
    document.querySelectorAll(".budget button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.keep) === keep)));
  }
  document.querySelector(".budget").addEventListener("click", (e) => { if (e.target.dataset.keep) draw(Number(e.target.dataset.keep)); });
  draw(64);

  syncControls();
  render();
})();
