// TalentMatch SPA: plain ES modules, no build step.
const $app = document.getElementById("app");
const S = { token: localStorage.getItem("tm_token"), user: null, tab: "cv", authMode: "login" };
const TABS = [["cv", "CV analizi"], ["matches", "Eşleşmeler"], ["plan", "Gelişim planı"], ["jobs", "İlanlar"], ["apps", "Başvurular"]];
const LEVEL_CLASS = { "İleri": "c-ok", "Orta": "c-ac", "Temel": "c-mid", "Başlangıç": "c-bad" };

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "");
function srcLink(j, small) {
  const u = safeUrl(j.source_url);
  if (!u) return "";
  let host = "";
  try { host = new URL(u).hostname; } catch { /* ignore */ }
  return `<a class="btn${small ? " sm" : ""}" href="${esc(u)}" target="_blank" rel="noopener noreferrer">${/(^|\.)linkedin\.com$/.test(host) ? "LinkedIn'de aç" : "İlana git"}</a>`;
}
const scoreColor = (n) => (n >= 70 ? "var(--ok)" : n >= 45 ? "var(--mid)" : "var(--bad)");

async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  if (S.token) headers.Authorization = "Bearer " + S.token;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch("/api" + path, { method, headers, body: form || (body ? JSON.stringify(body) : undefined) });
  if (res.status === 401 && S.token) { logout(); throw new Error("Oturum süresi doldu. Tekrar giriş yapın."); }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    throw new Error(typeof d === "string" ? d : d?.[0]?.msg || "İşlem tamamlanamadı. Tekrar deneyin.");
  }
  return data;
}

function notify(id, text, kind = "err") {
  const el = document.getElementById(id);
  if (el) el.innerHTML = text ? `<div class="msg ${kind}" role="status">${esc(text)}</div>` : "";
}

function logout() { localStorage.removeItem("tm_token"); S.token = null; S.user = null; boot(); }

// ---------- auth ----------
function authView() {
  const reg = S.authMode === "register";
  $app.innerHTML = `<div class="auth"><div class="brand"><i></i>TalentMatch</div>
  <div class="card"><h1>${reg ? "Hesap oluştur" : "Giriş yap"}</h1>
  <p class="lead">${reg ? "CV'nizi analiz edin, ilanlarla eşleşmeyi görün." : "Kaldığınız yerden devam edin."}</p>
  <form id="af">${reg ? `<label for="n">Ad soyad</label><input id="n" autocomplete="name">` : ""}
  <label for="e">E-posta</label><input id="e" type="email" autocomplete="email" required>
  <label for="p">Şifre${reg ? " (en az 8 karakter)" : ""}</label><input id="p" type="password" minlength="${reg ? 8 : 1}" autocomplete="${reg ? "new-password" : "current-password"}" required>
  <div id="am"></div><div class="row" style="margin-top:16px"><button class="btn pri" style="flex:1">${reg ? "Hesap oluştur" : "Giriş yap"}</button></div></form>
  <p class="mu" style="margin:14px 0 0">${reg ? "Zaten hesabınız var mı?" : "Hesabınız yok mu?"} <a href="#" id="sw">${reg ? "Giriş yapın" : "Hesap oluşturun"}</a></p></div></div>`;
  document.getElementById("sw").onclick = (ev) => { ev.preventDefault(); S.authMode = reg ? "login" : "register"; authView(); };
  document.getElementById("af").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = { email: document.getElementById("e").value, password: document.getElementById("p").value };
    if (reg) body.name = document.getElementById("n").value;
    try {
      const out = await api(reg ? "/auth/register" : "/auth/login", { method: "POST", body });
      S.token = out.token; S.user = out.user; localStorage.setItem("tm_token", out.token); shell();
    } catch (e) { notify("am", e.message); }
  };
}

// ---------- shell ----------
function shell() {
  $app.innerHTML = `<header class="bar"><div><div class="brand"><i></i>TalentMatch</div>
  <nav aria-label="Ana menü">${TABS.map(([k, n]) => `<button data-t="${k}" ${S.tab === k ? 'aria-current="page"' : ""}>${n}</button>`).join("")}</nav>
  <button class="btn link" id="lo" title="${esc(S.user?.email)}">Çıkış</button></div></header><main id="view"></main>`;
  $app.querySelectorAll("nav button").forEach((b) => (b.onclick = () => { S.tab = b.dataset.t; shell(); }));
  document.getElementById("lo").onclick = logout;
  const v = document.getElementById("view");
  v.innerHTML = '<p class="mu">Yükleniyor…</p>';
  ({ cv: cvView, matches: matchesView, plan: planView, jobs: jobsView, apps: appsView })[S.tab](v).catch((e) => (v.innerHTML = `<div class="msg err">${esc(e.message)}</div>`));
}
const noResume = `<div class="card empty">Önce <a href="#" data-go="cv">CV analizi</a> sekmesinden CV'nizi ekleyin.</div>`;
function bindGo(root) { root.querySelectorAll("[data-go]").forEach((a) => (a.onclick = (ev) => { ev.preventDefault(); S.tab = a.dataset.go; shell(); })); }

// ---------- CV ----------
async function cvView(v) {
  const r = await api("/resumes/latest");
  const p = r?.profile;
  const names = p ? Object.keys(p.skills).sort((a, b) => p.skills[b].credit - p.skills[a].credit) : [];
  v.innerHTML = `<h1>CV analizi</h1><p class="lead">PDF, DOCX veya TXT yükleyin ya da metni yapıştırın. Her yetkinlik için kanıt cümlesi, seviye ve yıl çıkarılır.</p>
  <div class="grid"><div class="card">
    <div class="drop" id="dz" tabindex="0" role="button"><b>CV dosyasını sürükleyin veya seçin</b>PDF, DOCX, TXT · en fazla 5 MB</div>
    <input type="file" id="fi" accept=".pdf,.docx,.txt" hidden>
    <label for="tx">veya CV metnini yapıştırın</label><textarea id="tx" placeholder="Deneyim, Eğitim, Yetenekler bölümleriyle…"></textarea>
    <div id="cm"></div>
    <div class="row" style="margin-top:12px"><button class="btn pri" id="an">Metni analiz et</button>${r ? '<button class="btn" id="rm">CV\'yi sil</button>' : ""}</div></div>
  <div>${p ? `<div class="card"><div class="stats"><div><b>${names.length}</b><span>yetkinlik</span></div><div><b>${p.years || "–"}</b><span>yıl deneyim</span></div><div><b>${p.word_count}</b><span>kelime</span></div></div>
    <p class="mu" style="margin:0 0 8px">Kaynak: ${esc(r.filename)}</p>
    ${names.map((k) => { const s = p.skills[k]; return `<span class="chip ${LEVEL_CLASS[s.level]}" title="${esc(s.evidence)}">${esc(k)} · ${s.level}${s.years ? " · " + s.years + " yıl" : ""}</span>`; }).join("") || '<span class="mu">Tanınan yetkinlik bulunamadı.</span>'}
    <p class="mu" style="margin:12px 0 0">Seviye; deneyim bölümünde geçmesi, tarih aralıkları ve ifade bağlamından hesaplanır. Bir etiketin üzerine gelince kanıt cümlesini görürsünüz.</p></div>`
    : '<div class="card empty">Analiz sonucu burada görünecek.</div>'}</div></div>`;
  const send = async (fn) => { try { notify("cm", "Analiz ediliyor…", "info"); await fn(); S.tab = "cv"; shell(); } catch (e) { notify("cm", e.message); } };
  const dz = document.getElementById("dz"), fi = document.getElementById("fi");
  const upload = (f) => f && send(() => { const fd = new FormData(); fd.append("file", f); return api("/resumes/upload", { method: "POST", form: fd }); });
  dz.onclick = () => fi.click();
  dz.onkeydown = (e) => (e.key === "Enter" || e.key === " ") && fi.click();
  fi.onchange = () => upload(fi.files[0]);
  dz.ondragover = (e) => { e.preventDefault(); dz.classList.add("over"); };
  dz.ondragleave = () => dz.classList.remove("over");
  dz.ondrop = (e) => { e.preventDefault(); dz.classList.remove("over"); upload(e.dataTransfer.files[0]); };
  document.getElementById("an").onclick = () => send(() => api("/resumes/text", { method: "POST", body: { text: document.getElementById("tx").value } }));
  const rm = document.getElementById("rm");
  if (rm) rm.onclick = async () => { await api("/resumes/latest", { method: "DELETE" }); shell(); };
}

// ---------- matches ----------
function ledger(res) {
  const total = res.rows.reduce((a, r) => a + r.max_points, 0) + 15 || 1;
  const seg = (cls, pts, label) => (pts > 0 ? `<i class="${cls}" style="width:${(pts / total) * 100}%" title="${esc(label)}"></i>` : "");
  return `<div class="ledger" role="img" aria-label="Puana katkı dağılımı">${res.rows.map((r) => seg(r.status === "match" ? "l-match" : "l-related", r.points, `${r.skill}: ${r.points} puan`)).join("")}${seg("l-exp", res.experience_points, `Deneyim: ${res.experience_points} puan`)}</div>
  <div class="legend"><span class="m">Eşleşen yetkinlik</span><span class="r">Yakın beceriden gelen</span><span class="e">Deneyim</span></div>`;
}
function matchCard(m) {
  const { job: j, result: r } = m;
  return `<article class="card"><div class="top"><div><h2>${esc(j.title)}</h2><span class="mu">${esc(j.company)}${j.location ? " · " + esc(j.location) : ""}</span><br>
    <span class="chip ${r.required_met === r.required_total ? "c-ok" : "c-mid"}">Zorunlu ${r.required_met}/${r.required_total}</span><span class="chip">${esc(r.verdict)}</span></div>
    <div class="score" style="color:${scoreColor(r.score)}">%${r.score}<small class="mu">${r.years} / ${r.min_years} yıl</small></div></div>
    ${ledger(r)}
    <details><summary>Bu puan nasıl hesaplandı?</summary><div class="tw"><table><thead><tr><th>Yetkinlik</th><th>Durum</th><th>Puan</th><th>Gerekçe</th></tr></thead><tbody>
    ${r.rows.map((x) => `<tr><td><b>${esc(x.skill)}</b><br><small>${x.importance === "required" ? "zorunlu" : "tercih"}</small></td>
      <td><span class="chip ${x.status === "match" ? "c-ok" : x.status === "related" ? "c-mid" : "c-bad"}">${x.status === "match" ? "Eşleşti" : x.status === "related" ? "Yakın: " + esc(x.via) : "Eksik"}</span>${x.level ? `<br><small>${esc(x.level)} seviye</small>` : ""}</td>
      <td>${x.points}/${x.max_points}</td><td><small>${esc(x.explanation)}${x.evidence ? `<br>“${esc(x.evidence)}”` : ""}</small></td></tr>`).join("")}
    </tbody></table></div><p class="mu" style="margin:8px 0 0">Puan = %85 yetkinlik kapsamı (zorunlu ağırlık 3, tercih 1) + %15 deneyim yılı.</p></details>
    <div class="row" style="margin-top:14px"><button class="btn pri" data-apply="${j.id}">Başvuru takibine ekle</button>${srcLink(j)}</div></article>`;
}
async function matchesView(v) {
  const d = await api("/matches");
  if (!d.has_resume) { v.innerHTML = `<h1>Eşleşmeler</h1>${noResume}`; return bindGo(v); }
  v.innerHTML = `<h1>Eşleşmeler</h1><p class="lead">İlanlar, CV'nizle uyum puanına göre sıralanır. Her puanın hangi yetkinlikten geldiğini açabilirsiniz.</p>${d.matches.map(matchCard).join("")}`;
  v.querySelectorAll("[data-apply]").forEach((b) => (b.onclick = async () => { b.disabled = true; await api("/applications", { method: "POST", body: { job_id: +b.dataset.apply } }); S.tab = "apps"; shell(); }));
}

// ---------- plan ----------
async function planView(v, ai = false) {
  const d = await api("/coach/plan" + (ai ? "?ai=true" : ""));
  if (!d.has_resume) { v.innerHTML = `<h1>Gelişim planı</h1>${noResume}`; return bindGo(v); }
  v.innerHTML = `<h1>Gelişim planı</h1><p class="lead">Öneriler, bir yetkinliği kazandığınızda ilanlardaki puanınızın ne kadar artacağı simüle edilerek sıralanır.</p>
  ${d.items.length ? d.items.map((p) => `<article class="card"><div class="top"><div><h2>${esc(p.skill)}</h2><span class="chip ${p.kind === "new" ? "c-ac" : "c-mid"}">${p.kind === "new" ? "Yeni yetkinlik" : "Seviyeyi yükselt"}</span><span class="chip">${esc(p.category)}</span></div>
    <span class="chip c-ok">ilan başına ~+${p.avg_gain} puan</span></div>
    <p style="margin:10px 0 4px">${esc(p.tip)}${p.leverage.length ? ` Elinizdeki ${p.leverage.map(esc).join(", ")} bilgisi öğrenmeyi hızlandırır.` : ""}</p>
    <p class="mu" style="margin:0">${p.jobs.length} ilanda etkili: ${p.jobs.map(esc).join(", ")}${p.resource ? ` · <a href="${esc(p.resource.url)}" target="_blank" rel="noopener">${esc(p.resource.name)}</a>` : ""}</p></article>`).join("")
    : '<div class="card empty">Tüm ilanlardaki yetkinlikleri karşılıyorsunuz.</div>'}
  ${d.ai_summary ? `<div class="card"><h2>30-60-90 günlük plan</h2><p style="white-space:pre-wrap;margin:6px 0 0">${esc(d.ai_summary)}</p></div>`
    : d.ai_available && d.items.length ? '<div class="row"><button class="btn" id="ai">Claude ile 30-60-90 günlük plan oluştur</button></div><div id="aim"></div>' : ""}`;
  const b = document.getElementById("ai");
  if (b) b.onclick = async () => { b.disabled = true; b.textContent = "Plan hazırlanıyor…"; await planView(v, true); };
}

// ---------- jobs ----------
async function jobsView(v) {
  const jobs = await api("/jobs");
  v.innerHTML = `<h1>İlanlar</h1><p class="lead">Bulduğunuz ilanın bağlantısını ve metnini yapıştırın. Yetkinlikler ve minimum deneyim otomatik çıkarılır, karttaki düğme sizi ilana götürür.</p>
  <div class="card"><div class="row"><div><label for="jt">Pozisyon</label><input id="jt"></div><div><label for="jc">Şirket</label><input id="jc"></div><div><label for="jl">Konum</label><input id="jl"></div></div>
  <label for="ju">İlan bağlantısı (LinkedIn vb., isteğe bağlı)</label><input id="ju" type="url" placeholder="https://www.linkedin.com/jobs/view/…"><label for="jd">İlan metni</label><textarea id="jd" placeholder="Zorunlu:&#10;- React, Node.js&#10;- En az 3 yıl deneyim&#10;Tercih edilen:&#10;- Docker"></textarea><div id="jm"></div>
  <div class="row" style="margin-top:12px"><button class="btn pri" id="ja">İlanı ekle</button></div></div>
  ${jobs.map((j) => `<div class="card"><div class="top"><div><h2>${esc(j.title)}</h2><span class="mu">${esc(j.company)}${j.location ? " · " + esc(j.location) : ""} · min. ${j.min_years} yıl</span></div><div class="row" style="flex:none">${srcLink(j, true)}${j.own ? `<button class="btn sm" data-del="${j.id}">Sil</button>` : '<span class="chip">Örnek ilan</span>'}</div></div>
  <div style="margin-top:8px">${j.required.map((s) => `<span class="chip c-ac">${esc(s)}</span>`).join("")}${j.preferred.map((s) => `<span class="chip">${esc(s)}</span>`).join("")}</div></div>`).join("")}`;
  document.getElementById("ja").onclick = async () => {
    try {
      await api("/jobs", { method: "POST", body: { title: document.getElementById("jt").value, company: document.getElementById("jc").value, location: document.getElementById("jl").value, source_url: document.getElementById("ju").value, description: document.getElementById("jd").value } });
      shell();
    } catch (e) { notify("jm", e.message); }
  };
  v.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => { await api("/jobs/" + b.dataset.del, { method: "DELETE" }); shell(); }));
}

// ---------- applications ----------
async function appsView(v) {
  const { items, statuses } = await api("/applications");
  v.innerHTML = `<h1>Başvurular</h1><p class="lead">Durumu ve notları güncelleyin; değişiklikler otomatik kaydedilir.</p>
  <div class="cols">${statuses.map((s) => `<div><b>${items.filter((a) => a.status === s).length}</b><span class="mu">${s}</span></div>`).join("")}</div>
  ${items.length ? items.map((a) => `<div class="card" data-id="${a.id}"><div class="top"><div><h2>${esc(a.job.title)}</h2><span class="mu">${esc(a.job.company)} · eşleşme %${a.match_score}</span></div><div class="row" style="flex:none">${srcLink(a.job, true)}<button class="btn sm" data-rm="${a.id}">Sil</button></div></div>
  <div class="row" style="margin-top:10px"><select data-st="${a.id}" aria-label="Durum">${statuses.map((s) => `<option ${s === a.status ? "selected" : ""}>${s}</option>`).join("")}</select><input data-nt="${a.id}" value="${esc(a.notes)}" placeholder="Not ekle" aria-label="Not"></div></div>`).join("")
  : '<div class="card empty">Henüz başvuru yok. Eşleşmeler sekmesinden bir ilanı takibe ekleyin.</div>'}`;
  v.querySelectorAll("[data-st]").forEach((s) => (s.onchange = async () => { await api("/applications/" + s.dataset.st, { method: "PATCH", body: { status: s.value } }); appsView(v); }));
  v.querySelectorAll("[data-nt]").forEach((i) => (i.onchange = () => api("/applications/" + i.dataset.nt, { method: "PATCH", body: { notes: i.value } })));
  v.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = async () => { await api("/applications/" + b.dataset.rm, { method: "DELETE" }); appsView(v); }));
}

// ---------- boot ----------
async function boot() {
  if (!S.token) return authView();
  try { S.user = await api("/auth/me"); shell(); } catch { authView(); }
}
boot();
