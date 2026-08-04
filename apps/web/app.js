const $ = (sel) => document.querySelector(sel);
const resultsEl = $("#results");
const detailBody = $("#detailBody");
const metaCounts = $("#metaCounts");
const actionStatus = $("#actionStatus");
const resultsTitle = $("#resultsTitle");

let activeType = "";

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json();
  return res.text();
}

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function refreshMeta() {
  const meta = await api("/v1/meta");
  const c = meta.counts || {};
  metaCounts.innerHTML = `
    <strong>${c.entities ?? 0}</strong> entities ·
    <strong>${c.claims ?? 0}</strong> claims ·
    <strong>${c.meals ?? 0}</strong> meals ·
    <strong>${c.literature_updates ?? 0}</strong> literature hits<br/>
    package ${escapeHtml(c.package_version || meta.package_version || "?")}
  `;
}

function renderEntityCards(items) {
  return items
    .map(
      (e) => `
    <article class="card" data-kind="entity" data-id="${escapeHtml(e.id)}">
      <div class="kicker">${escapeHtml(e.type)}</div>
      <h3>${escapeHtml(e.name)}</h3>
      <p>${escapeHtml(e.summary || "")}</p>
    </article>`
    )
    .join("");
}

function renderMealCards(items) {
  return items
    .map(
      (m) => `
    <article class="card" data-kind="meal" data-id="${escapeHtml(m.id)}">
      <div class="kicker">meal</div>
      <h3>${escapeHtml(m.name)}</h3>
      <p>${escapeHtml(m.summary || "")}</p>
    </article>`
    )
    .join("");
}

function renderLitCards(items) {
  return items
    .map(
      (l) => `
    <article class="card" data-kind="lit" data-id="${escapeHtml(l.id)}">
      <div class="kicker">${escapeHtml(l.pipeline || "literature")} · ${escapeHtml(l.entity_id || "")}</div>
      <h3>${escapeHtml(l.title || "Untitled")}</h3>
      <p>${escapeHtml((l.abstract || "").slice(0, 180))}${(l.abstract || "").length > 180 ? "…" : ""}</p>
    </article>`
    )
    .join("");
}

function renderClaimCards(items) {
  return items
    .map(
      (c) => `
    <article class="card" data-kind="claim" data-id="${escapeHtml(c.id)}">
      <div class="kicker">${escapeHtml(c.status || "claim")} · ${escapeHtml(c.evidence_grade || "")}</div>
      <h3>${escapeHtml((c.statement || "").slice(0, 120))}${(c.statement || "").length > 120 ? "…" : ""}</h3>
      <p>${escapeHtml(c.subject_id || "")} → ${escapeHtml(c.object_id || "")}</p>
    </article>`
    )
    .join("");
}

async function doSearch() {
  const q = $("#q").value.trim();
  resultsTitle.textContent = q ? `Search: ${q}` : "Browse";
  resultsEl.innerHTML = `<p class="muted">Loading…</p>`;
  try {
    if (!q) {
      if (activeType === "__meals__") return browseMeals();
      if (activeType === "__lit__") return browseLit();
      const type = activeType || undefined;
      const data = await api(`/v1/entities?limit=40${type ? `&type=${encodeURIComponent(type)}` : ""}`);
      resultsEl.innerHTML = renderEntityCards(data.items || []) || `<p class="muted">No items.</p>`;
      bindCards();
      return;
    }
    const typeParam = activeType && !activeType.startsWith("__") ? `&type=${encodeURIComponent(activeType)}` : "";
    const data = await api(`/v1/search?q=${encodeURIComponent(q)}${typeParam}`);
    const html = [
      renderEntityCards(data.entities || []),
      renderMealCards(data.meals || []),
      renderClaimCards(data.claims || []),
    ].join("");
    resultsEl.innerHTML = html || `<p class="muted">No matches.</p>`;
    bindCards();
  } catch (err) {
    resultsEl.innerHTML = `<p class="muted">Error: ${escapeHtml(err.message)}</p>`;
  }
}

async function browseMeals() {
  resultsTitle.textContent = "Meals";
  const data = await api("/v1/meals");
  resultsEl.innerHTML = renderMealCards(data.items || []) || `<p class="muted">No meals yet.</p>`;
  bindCards();
}

async function browseLit() {
  resultsTitle.textContent = "Latest research updates";
  const data = await api("/v1/literature/recent?limit=40");
  resultsEl.innerHTML = renderLitCards(data.items || []) || `<p class="muted">No literature yet. Run auto-update.</p>`;
  bindCards(data.items || []);
}

function bindCards(litItems = []) {
  resultsEl.querySelectorAll(".card").forEach((el) => {
    el.addEventListener("click", async () => {
      const kind = el.dataset.kind;
      const id = el.dataset.id;
      detailBody.innerHTML = `<p class="muted">Loading…</p>`;
      try {
        if (kind === "entity") {
          const data = await api(`/v1/entities/${encodeURIComponent(id)}`);
          const graph = await api(`/v1/graph/${encodeURIComponent(id)}`);
          detailBody.innerHTML = `
            <div class="kicker">${escapeHtml(data.entity.type)}</div>
            <h3>${escapeHtml(data.entity.name)}</h3>
            <p>${escapeHtml(data.entity.summary || "")}</p>
            <p><span class="pill">${escapeHtml(data.entity.id)}</span></p>
            <h4>Claims</h4>
            ${(data.claims || [])
              .map(
                (c) => `
              <div class="claim">
                <div><span class="pill">${escapeHtml(c.status)}</span>
                <span class="pill">${escapeHtml(c.evidence_grade || "")}</span></div>
                <p>${escapeHtml(c.statement)}</p>
              </div>`
              )
              .join("") || "<p class='muted'>No claims linked.</p>"}
            <h4>Neighbors</h4>
            <p>${(graph.neighbors || []).map((n) => escapeHtml(n.name)).join(" · ") || "—"}</p>
          `;
        } else if (kind === "meal") {
          const m = await api(`/v1/meals/${encodeURIComponent(id)}`);
          detailBody.innerHTML = `
            <div class="kicker">meal</div>
            <h3>${escapeHtml(m.name)}</h3>
            <p>${escapeHtml(m.summary || "")}</p>
            <p>Goals: ${(m.goal_ids || []).map((g) => `<span class="pill">${escapeHtml(g)}</span>`).join(" ") || "—"}</p>
            <h4>Items</h4>
            <ul>${(m.items || [])
              .map((i) => `<li>${escapeHtml(i.label || i.food_id || "")} ${i.notes ? "— " + escapeHtml(i.notes) : ""}</li>`)
              .join("")}</ul>
          `;
        } else if (kind === "claim") {
          const data = await api(`/v1/claims/${encodeURIComponent(id)}`);
          detailBody.innerHTML = `
            <div class="kicker">claim</div>
            <h3>${escapeHtml(data.claim.statement)}</h3>
            <p><span class="pill">${escapeHtml(data.claim.status)}</span>
               <span class="pill">${escapeHtml(data.claim.evidence_grade || "")}</span></p>
            <p>${escapeHtml(data.claim.subject_id)} → ${escapeHtml(data.claim.object_id)} (${escapeHtml(data.claim.relation)})</p>
            <h4>Sources</h4>
            <ul>${(data.sources || [])
              .map(
                (s) =>
                  `<li>${escapeHtml(s.title)} (${escapeHtml(s.year || "")}) ${
                    s.pmid ? `PMID ${escapeHtml(s.pmid)}` : ""
                  }</li>`
              )
              .join("") || "<li class='muted'>None</li>"}</ul>
          `;
        } else if (kind === "lit") {
          const item = litItems.find((x) => String(x.id) === String(id));
          if (!item) {
            detailBody.innerHTML = `<p class="muted">Open Latest research again to inspect this hit.</p>`;
            return;
          }
          detailBody.innerHTML = `
            <div class="kicker">${escapeHtml(item.pipeline)}</div>
            <h3>${escapeHtml(item.title || "")}</h3>
            <p><span class="pill">${escapeHtml(item.entity_id || "")}</span>
               <span class="pill">${escapeHtml(item.study_type_guess || "")}</span></p>
            <p>${escapeHtml(item.abstract || "No abstract stored.")}</p>
            <p>${
              item.url
                ? `<a href="${escapeHtml(item.url)}" target="_blank" rel="noreferrer">Open source</a>`
                : item.pmid
                  ? `<a href="https://pubmed.ncbi.nlm.nih.gov/${escapeHtml(item.pmid)}/" target="_blank" rel="noreferrer">PubMed ${escapeHtml(item.pmid)}</a>`
                  : ""
            }</p>
          `;
        }
      } catch (err) {
        detailBody.innerHTML = `<p class="muted">Error: ${escapeHtml(err.message)}</p>`;
      }
    });
  });
}

$("#btnSearch").addEventListener("click", doSearch);
$("#q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") doSearch();
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    if (chip.dataset.browse === "meals") {
      activeType = "__meals__";
      browseMeals();
      return;
    }
    if (chip.dataset.browse === "literature") {
      activeType = "__lit__";
      browseLit();
      return;
    }
    activeType = chip.dataset.type || "";
    doSearch();
  });
});

$("#btnAutoUpdate").addEventListener("click", async () => {
  const btn = $("#btnAutoUpdate");
  btn.disabled = true;
  actionStatus.textContent = "Searching PubMed + OpenAlex (this can take a minute)…";
  try {
    const data = await api("/v1/admin/auto-update?days=30&limit=3", { method: "POST" });
    actionStatus.textContent = data.ok
      ? `Update finished. Showing latest hits.`
      : `Update finished with errors. returncode=${data.returncode}`;
    await refreshMeta();
    activeType = "__lit__";
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    document.querySelector('[data-browse="literature"]').classList.add("active");
    await browseLit();
  } catch (err) {
    actionStatus.textContent = `Auto-update failed: ${err.message}`;
  } finally {
    btn.disabled = false;
  }
});

$("#btnSeed").addEventListener("click", async () => {
  actionStatus.textContent = "Reseeding…";
  try {
    const data = await api("/v1/admin/seed?force=true", { method: "POST" });
    actionStatus.textContent = `Seeded: ${JSON.stringify(data.counts)}`;
    await refreshMeta();
    await doSearch();
  } catch (err) {
    actionStatus.textContent = `Seed failed: ${err.message}`;
  }
});

$("#entityForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = {
    id: fd.get("id").trim(),
    type: fd.get("type"),
    name: fd.get("name").trim(),
    summary: fd.get("summary").trim(),
    aliases: [],
    tags: [],
  };
  try {
    await api("/v1/entities", { method: "POST", body: JSON.stringify(body) });
    actionStatus.textContent = `Saved entity ${body.id}`;
    e.target.reset();
    await refreshMeta();
    $("#q").value = body.name;
    await doSearch();
  } catch (err) {
    actionStatus.textContent = `Save entity failed: ${err.message}`;
  }
});

$("#mealForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const goal_ids = String(fd.get("goal_ids") || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const food_ids = String(fd.get("food_ids") || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const body = {
    id: fd.get("id").trim(),
    name: fd.get("name").trim(),
    summary: fd.get("summary").trim(),
    goal_ids,
    supports: goal_ids,
    items: food_ids.map((food_id) => ({ food_id, label: food_id, notes: null })),
  };
  try {
    await api("/v1/meals", { method: "POST", body: JSON.stringify(body) });
    actionStatus.textContent = `Saved meal ${body.id}`;
    e.target.reset();
    await refreshMeta();
    activeType = "__meals__";
    await browseMeals();
  } catch (err) {
    actionStatus.textContent = `Save meal failed: ${err.message}`;
  }
});

refreshMeta().then(doSearch).catch((err) => {
  metaCounts.textContent = `API error: ${err.message}`;
});
