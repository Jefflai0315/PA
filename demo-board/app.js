const $ = (sel, root = document) => root.querySelector(sel);

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function normText(s) {
  return String(s ?? "").toLowerCase();
}

function badge(label, kind) {
  const el = document.createElement("span");
  el.className = `badge ${kind ? `badge--${kind}` : ""}`.trim();
  el.textContent = label;
  return el;
}

function mediaFigure(m) {
  const fig = document.createElement("figure");
  fig.className = `media ${m.full ? "media--full" : ""}`.trim();

  if (m.type === "video") {
    const v = document.createElement("video");
    v.src = m.src;
    v.controls = true;
    v.playsInline = true;
    if (m.loop) v.loop = true;
    if (m.muted) v.muted = true;
    fig.appendChild(v);
  } else {
    const img = document.createElement("img");
    img.src = m.src;
    img.alt = m.caption ?? "";
    img.loading = "lazy";
    fig.appendChild(img);
  }

  if (m.caption) {
    const cap = document.createElement("figcaption");
    cap.textContent = m.caption;
    fig.appendChild(cap);
  }
  return fig;
}

function cardHasMedia(card) {
  const media = card.media ?? [];
  return media.some((m) => m?.src);
}

function renderCard(card, sectionKey) {
  const tpl = $("#tplCard");
  const el = tpl.content.firstElementChild.cloneNode(true);

  $(".card__title", el).textContent = card.title ?? "Untitled";

  const badges = $(".card__badges", el);
  badges.appendChild(badge(sectionKey, "a"));
  if (card.tags?.length) {
    for (const t of card.tags.slice(0, 4)) badges.appendChild(badge(t, "b"));
  }
  if (card.status) badges.appendChild(badge(card.status, card.status === "done" ? "c" : "warn"));

  const mediaWrap = $(".card__media", el);
  for (const m of card.media ?? []) {
    if (!m?.src) continue;
    mediaWrap.appendChild(mediaFigure(m));
  }

  $(".card__prompt", el).textContent = card.prompt ?? "";
  $(".card__notes", el).innerHTML = escapeHtml(card.notes ?? "").replaceAll("\n", "<br />");

  el.dataset.hasMedia = cardHasMedia(card) ? "1" : "0";
  el.dataset.search = normText(
    [
      sectionKey,
      card.title,
      card.prompt,
      card.notes,
      ...(card.tags ?? []),
      ...(card.media ?? []).map((m) => m.caption),
    ].join(" ")
  );

  return el;
}

function renderSection(sec) {
  const tpl = $("#tplSection");
  const el = tpl.content.firstElementChild.cloneNode(true);

  $(".section__title", el).textContent = `${sec.key}. ${sec.title ?? ""}`.trim();
  $(".section__desc", el).textContent = sec.description ?? "";

  const grid = $(".grid", el);
  for (const c of sec.cards ?? []) grid.appendChild(renderCard(c, sec.key));

  return el;
}

async function loadData() {
  const res = await fetch("./data.json", { cache: "no-store" });
  if (!res.ok) throw new Error(`Failed to load data.json (${res.status})`);
  return res.json();
}

function applyFilters() {
  const q = normText($("#q").value);
  const hideEmpty = $("#hideEmpty").checked;

  for (const card of document.querySelectorAll(".card")) {
    const matches = !q || card.dataset.search.includes(q);
    const emptyOk = !hideEmpty || card.dataset.hasMedia === "1" || normText($(".card__prompt", card)?.textContent).length > 0;
    card.style.display = matches && emptyOk ? "" : "none";
  }
}

function setCompact() {
  document.body.classList.toggle("compact", $("#compact").checked);
}

async function boot() {
  const content = $("#content");
  content.innerHTML = "";

  const data = await loadData();
  $("#meta").textContent = `Dataset: ${data.meta?.title ?? "Untitled"} • Updated: ${data.meta?.updated ?? "?"} • Items: ${
    (data.sections ?? []).reduce((n, s) => n + (s.cards?.length ?? 0), 0)
  }`;

  for (const sec of data.sections ?? []) content.appendChild(renderSection(sec));

  applyFilters();
  setCompact();
}

$("#btnReload").addEventListener("click", () => boot().catch(showError));
$("#q").addEventListener("input", applyFilters);
$("#hideEmpty").addEventListener("change", applyFilters);
$("#compact").addEventListener("change", setCompact);

function showError(err) {
  const content = $("#content");
  content.innerHTML = `
    <div class="callout">
      <div class="callout__title">Couldn’t load demo data</div>
      <div class="callout__body">
        <div style="margin-bottom:8px">${escapeHtml(err?.message ?? String(err))}</div>
        <div class="muted">Make sure you opened <code>index.html</code> from <code>demo-board/</code> and that <code>data.json</code> is valid JSON.</div>
      </div>
    </div>
  `;
}

boot().catch(showError);

