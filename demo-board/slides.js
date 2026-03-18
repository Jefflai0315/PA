const $ = (sel, root = document) => root.querySelector(sel);

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function loadData() {
  const res = await fetch("./data.json", { cache: "no-store" });
  if (!res.ok) throw new Error(`Failed to load data.json (${res.status})`);
  return res.json();
}

function makeTag(t) {
  const el = document.createElement("span");
  el.className = "tag";
  el.textContent = t;
  return el;
}

function mediaFigure(m) {
  const tpl = $("#tplMedia");
  const fig = tpl.content.firstElementChild.cloneNode(true);
  if (m.full) fig.classList.add("media--full");

  const frame = $(".media__frame", fig);
  if (m.type === "video") {
    const v = document.createElement("video");
    v.src = m.src;
    v.controls = true;
    v.playsInline = true;
    if (m.loop) v.loop = true;
    if (m.muted) v.muted = true;
    frame.appendChild(v);
  } else {
    const img = document.createElement("img");
    img.src = m.src;
    img.alt = m.caption ?? "";
    img.loading = "eager";
    frame.appendChild(img);
  }

  $(".media__cap", fig).textContent = m.caption ?? "";
  return fig;
}

function buildSlides(data) {
  // Slide 0: title
  const slides = [
    {
      kind: "title",
      kicker: "PAHQ networking session",
      title: data.meta?.title ?? "PA AI Avatar Demo",
      desc: `Updated: ${data.meta?.updated ?? "?"} • Sections: ${(data.sections ?? []).length}`,
      prompt: "",
      notes:
        "Use ←/→ to navigate. O for overview. F for fullscreen.\n\nSuggested run: A (before/after) → B (10 quick clips) → C (1–2 wow) → D (30s story) → E (mining) → F (bonus) → G (takeaway).",
      tags: ["controls", "run-of-show"],
      media: [],
      footerLeft: "Tip: keep live generation minimal; show pre-made outputs.",
    },
  ];

  for (const sec of data.sections ?? []) {
    // Section intro slide
    slides.push({
      kind: "section",
      kicker: `Section ${sec.key}`,
      title: `${sec.key}. ${sec.title ?? ""}`.trim(),
      desc: sec.description ?? "",
      prompt: "",
      notes: "",
      tags: [],
      media: [],
      footerLeft: "",
    });

    const cards = sec.cards ?? [];
    if (!cards.length) {
      slides.push({
        kind: "empty",
        kicker: `Section ${sec.key}`,
        title: "No items yet",
        desc: "Drop outputs into assets folders, then run build-manifest.py.",
        prompt: "",
        notes: "",
        tags: ["pending"],
        media: [],
        footerLeft: "",
      });
      continue;
    }

    for (const c of cards) {
      slides.push({
        kind: "card",
        kicker: `Section ${sec.key}`,
        title: c.title ?? "Untitled",
        desc: sec.title ?? "",
        prompt: c.prompt ?? "",
        notes: c.notes ?? "",
        tags: [...(c.tags ?? []), ...(c.status ? [c.status] : [])],
        media: (c.media ?? []).filter((m) => m?.src),
        footerLeft: "",
      });
    }
  }

  return slides;
}

function renderSlide(slide, idx, total) {
  const tpl = $("#tplSlide");
  const el = tpl.content.firstElementChild.cloneNode(true);

  $(".slide__kicker", el).textContent = slide.kicker ?? "";
  $(".slide__title", el).textContent = slide.title ?? "";
  $(".slide__desc", el).textContent = slide.desc ?? "";

  const mediaWrap = $(".slide__media", el);
  for (const m of slide.media ?? []) mediaWrap.appendChild(mediaFigure(m));

  $(".slide__prompt", el).textContent = slide.prompt ?? "";
  $(".slide__notes", el).innerHTML = escapeHtml(slide.notes ?? "").replaceAll("\n", "<br />");

  const tags = $(".slide__tags", el);
  for (const t of slide.tags ?? []) tags.appendChild(makeTag(t));

  $(".slide__footerLeft", el).textContent = slide.footerLeft ?? "";
  $(".slide__footerRight", el).textContent = `${idx + 1} / ${total}`;

  return el;
}

function setCounter(idx, total) {
  $("#counter").textContent = `${idx + 1} / ${total}`;
}

function toggleOverview(open) {
  const ov = $("#overview");
  ov.setAttribute("aria-hidden", open ? "false" : "true");
}

function isOverviewOpen() {
  return $("#overview").getAttribute("aria-hidden") === "false";
}

function requestFullscreen() {
  const el = document.documentElement;
  if (!document.fullscreenElement && el.requestFullscreen) return el.requestFullscreen();
  if (document.fullscreenElement && document.exitFullscreen) return document.exitFullscreen();
}

function buildOverview(slides, onJump) {
  const grid = $("#overviewGrid");
  grid.innerHTML = "";
  slides.forEach((s, i) => {
    const t = document.createElement("div");
    t.className = "thumb";
    t.innerHTML = `
      <div class="thumb__kicker">${escapeHtml(s.kicker ?? "")}</div>
      <div class="thumb__title">${escapeHtml(s.title ?? "")}</div>
      <div class="thumb__desc">${escapeHtml(s.desc ?? "")}</div>
    `;
    t.addEventListener("click", () => onJump(i));
    grid.appendChild(t);
  });
}

async function boot() {
  const data = await loadData();
  $("#deckTitle").textContent = data.meta?.title ?? "PA AI Avatar Slides";
  $("#deckMeta").textContent = `Updated: ${data.meta?.updated ?? "?"} • Use ←/→ • O overview • F fullscreen`;

  const slides = buildSlides(data);
  let idx = 0;

  const stage = $("#stage");

  function go(nextIdx) {
    idx = Math.max(0, Math.min(slides.length - 1, nextIdx));
    stage.innerHTML = "";
    stage.appendChild(renderSlide(slides[idx], idx, slides.length));
    setCounter(idx, slides.length);
  }

  function prev() {
    if (isOverviewOpen()) return;
    go(idx - 1);
  }

  function next() {
    if (isOverviewOpen()) return;
    go(idx + 1);
  }

  function jump(i) {
    toggleOverview(false);
    go(i);
  }

  $("#btnPrev").addEventListener("click", prev);
  $("#btnNext").addEventListener("click", next);
  $("#btnOverview").addEventListener("click", () => toggleOverview(!isOverviewOpen()));
  $("#btnFullscreen").addEventListener("click", () => requestFullscreen());

  document.addEventListener("keydown", (e) => {
    const k = e.key.toLowerCase();
    if (k === "arrowleft" || k === "pageup") return prev();
    if (k === "arrowright" || k === "pagedown" || k === " ") return next();
    if (k === "home") return go(0);
    if (k === "end") return go(slides.length - 1);
    if (k === "o") return toggleOverview(!isOverviewOpen());
    if (k === "f") return requestFullscreen();
    if (k === "escape") return toggleOverview(false);
  });

  $("#overview").addEventListener("click", (e) => {
    if (e.target === $("#overview")) toggleOverview(false);
  });

  buildOverview(slides, jump);
  go(0);
}

boot().catch((err) => {
  const stage = $("#stage");
  stage.innerHTML = `<div class="loading">Couldn’t load slides: ${escapeHtml(err?.message ?? String(err))}</div>`;
});

