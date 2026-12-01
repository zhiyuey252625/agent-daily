"use strict";
const M = globalThis.ReaderModel,
  $ = (id) => document.getElementById(id);
const KEYS = {
  feed: "agent-daily.feed.v1",
  prefs: "agent-daily.preferences.v1",
};
let feed = null,
  filter = "all",
  activeView = "today",
  installPrompt = null,
  busy = false,
  toastTimer,
  selectedUrl = null,
  renderedDay = null;
let prefs = { version: 1, read: {}, saved: {}, font: 16 };
function esc(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}
function localGet(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || "null");
  } catch {
    return null;
  }
}
function localPut(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").hidden = true), 4200);
}
function validPrefs(value) {
  if (
    !value ||
    value.version !== 1 ||
    !value.read ||
    !value.saved ||
    typeof value.read !== "object" ||
    typeof value.saved !== "object" ||
    Array.isArray(value.read) ||
    Array.isArray(value.saved) ||
    ![16, 18, 20].includes(value.font)
  )
    throw new Error("记录格式不正确");
  for (const group of [value.read, value.saved]) {
    if (Object.keys(group).length > 10000) throw new Error("记录数量过多");
    for (const [url, flag] of Object.entries(group)) {
      if (!M.safeLink(url) || typeof flag !== "boolean")
        throw new Error("记录包含无效链接");
    }
  }
  return value;
}
try {
  const previous = localGet(KEYS.prefs);
  if (previous) prefs = validPrefs(previous);
} catch {
  toast("旧记录格式异常，暂用空白记录；原存储尚未覆盖。");
}
function loadFeed(value) {
  try {
    return M.validate(value);
  } catch {
    return null;
  }
}
feed = M.preferred(
  loadFeed(localGet(KEYS.feed)),
  loadFeed(globalThis.AGENT_DAILY_BOOTSTRAP),
);
function network(message, kind = "") {
  $("network").textContent = message;
  $("network").className = "network " + kind;
}
function link(a) {
  return esc(M.safeLink(a.url) || "#");
}
function title(a) {
  return esc(a.title);
}
function flags(url) {
  return { read: !!prefs.read[url], saved: !!prefs.saved[url] };
}
function controls(a, compact = false) {
  const f = flags(a.url);
  return compact
    ? `<div class="library-actions"><button class="outline ${f.read ? "is-on" : ""}" data-toggle="read" data-url="${esc(a.url)}">${f.read ? "✓ 已读" : "标为已读"}</button><button class="outline ${f.saved ? "is-on" : ""}" data-toggle="saved" data-url="${esc(a.url)}">${f.saved ? "★ 已收藏" : "☆ 收藏"}</button></div>`
    : `<div class="actions"><a class="primary" href="${link(a)}" target="_blank" rel="noopener noreferrer">阅读原文 <span>↗</span></a><button class="outline ${f.saved ? "is-on" : ""}" data-toggle="saved" data-url="${esc(a.url)}" aria-label="${f.saved ? "取消收藏" : "收藏文章"}" aria-pressed="${f.saved}">${f.saved ? "★" : "☆"}</button><button class="outline ${f.read ? "is-on" : ""}" data-toggle="read" data-url="${esc(a.url)}" aria-label="${f.read ? "取消已读" : "标记为已读"}" aria-pressed="${f.read}">✓</button></div>`;
}
function articleHTML(a, isToday) {
  return `<article class="article-card"><div class="cover"><div class="eyebrow">${isToday ? "TODAY’S PICK / 今日精选" : "FROM YOUR SHELF / 上次推荐 · 非今日更新"}</div><h2 lang="en">${title(a)}</h2><div class="meta"><span>${esc(a.publisher)}</span><span>发布 ${esc(a.published)}</span><span>约 ${esc(a.reading_minutes)} 分钟 · 英文</span></div><div class="tags">${a.topics.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div></div>
<div class="article-body">${controls(a)}<p class="mini-info">${esc(a.kind)} · 推荐于 ${esc(a.recommended_on)}<br>${esc(a.why)}</p></div>
<section class="chapter green"><div class="chapter-label"><span>01 / 中文概念导读</span><button class="size-button" id="font-size" aria-label="调整导读字号，当前 ${prefs.font} 像素">Aa ${prefs.font}</button></div><h3>${esc(a.topics[0])}，先理解这一点</h3><p>${esc(a.guide)}</p><p class="disclaimer">这是主题学习提示，不是原文的逐篇摘要或翻译。</p></section>
<section class="chapter"><div class="chapter-label">02 / 带着问题阅读</div><h3>读的时候，留意什么？</h3><p>${esc(a.question)}</p><div class="exercise"><b>读后练习 / 约 3 分钟</b><p>${esc(a.exercise)}</p></div></section>
<section class="chapter"><div class="chapter-label">03 / 可追溯的原文片段</div><blockquote class="excerpt" lang="en">${esc(a.excerpt)}</blockquote><p class="disclaimer">摘自抓取的原文，完整上下文以原文为准。仅这段摘录和中文导读被缓存，原文全文仍需联网。</p></section></article>`;
}
function renderLibrary() {
  if (!feed) return;
  const entries = feed.history.filter(
    (a) => filter === "all" || !!prefs[filter][a.url],
  );
  $("library").innerHTML = entries.length
    ? entries
        .map(
          (a) =>
            `<article class="library-card"><div class="meta">推荐 ${esc(a.recommended_on)} · ${flags(a.url).read ? "✓ 已读" : "待阅读"}</div><h2 lang="en">${title(a)}</h2><button class="text-button" data-open="${esc(a.url)}">查看缓存导读 →</button><div class="meta">${esc(a.publisher)} · 约 ${esc(a.reading_minutes)} 分钟</div>${controls(a, true)}</article>`,
        )
        .join("")
    : '<div class="empty">这里还没有文章。<br>阅读或收藏后，再回来看看。</div>';
}
function render() {
  document.documentElement.style.setProperty("--reading", prefs.font + "px");
  if (!feed) {
    $("saved-label").textContent = "暂无可阅读内容";
    $("article").innerHTML =
      '<div class="empty">还没有缓存内容。<br>请联网后点击“检查更新”。</div>';
    return;
  }
  const view = M.view(feed);
  renderedDay = view.today;
  if (selectedUrl) {
    const selected = feed.history.find((a) => a.url === selectedUrl);
    if (selected) {
      view.article = selected;
      view.isToday = selected.recommended_on === view.today;
    } else selectedUrl = null;
  }
  $("back-today").hidden = !selectedUrl;
  $("day-label").textContent = view.today.replaceAll("-", ".") + " / 每日阅读";
  $("saved-label").textContent =
    `${feed.history.length} 篇可阅读 · ${feed.history.filter((a) => flags(a.url).read).length} 篇已读`;
  $("article").innerHTML = view.article
    ? articleHTML(view.article, view.isToday)
    : '<div class="empty">暂时没有符合条件的文章。<br>服务器下次更新后可以再来查看。</div>';
  renderLibrary();
  $("sources").innerHTML = (feed.sources || [])
    .map(
      (s) =>
        `<article class="plain-card"><div class="source-kicker">${esc(s.kind)}</div><h2>${esc(s.name)}</h2><p>${esc(s.note)}</p><a class="source-link" href="${esc(M.safeLink(s.home) || "#")}" target="_blank" rel="noopener noreferrer">查看来源 ↗</a></article>`,
    )
    .join("");
  const updated = new Date(feed.generated_at);
  $("build-time").textContent =
    "本站内容最后生成：" +
    (Number.isNaN(updated.valueOf()) ? "日期未知" : updated.toLocaleString()) +
    "。推荐日期按 UTC" +
    (feed.utc_offset_hours >= 0 ? "+" : "") +
    feed.utc_offset_hours +
    " 计算。";
}
async function sync(userInitiated = false) {
  if (busy) return;
  busy = true;
  $("refresh").disabled = true;
  $("refresh").textContent = "正在检查…";
  network("正在检查服务器上的推荐…");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const response = await fetch("./daily.json?t=" + Date.now(), {
      cache: "no-store",
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    const text = await response.text();
    if (text.length > 5000000) throw new Error("数据过大");
    const candidate = M.validate(JSON.parse(text));
    const previous = JSON.stringify(feed);
    feed = M.preferred(feed, candidate);
    const stored = localPut(KEYS.feed, feed);
    if (previous !== JSON.stringify(feed) || renderedDay !== M.view(feed).today)
      render();
    const view = M.view(feed);
    network(
      (view.isToday
        ? "今日推荐已同步"
        : "已连接网站 · 今日推荐尚未生成，显示上次内容") +
        (feed.warnings?.length ? " · 部分来源抓取失败" : "") +
        (stored ? " · 已保存在本机" : " · 本机存储不可用"),
      view.isToday ? "online" : "offline",
    );
    if (userInitiated)
      toast(
        view.isToday
          ? "已同步今天的推荐"
          : "已检查网站；今天尚无新推荐，不会把旧文标成今日更新",
      );
  } catch {
    render();
    network(
      feed
        ? "当前无法连接网站 · 显示本机缓存，请留意推荐日期"
        : "当前无法连接网站，且没有缓存。请联网后重试。",
      "offline",
    );
    if (userInitiated) toast("暂时无法更新，已保留本机内容");
  } finally {
    clearTimeout(timeout);
    busy = false;
    $("refresh").disabled = false;
    $("refresh").textContent = "↻ 检查更新";
  }
}
function persistPrefs() {
  const okay = localPut(KEYS.prefs, prefs);
  if (!okay) toast("浏览器存储不可用：本次修改只在当前页面保留。");
  return okay;
}
document.addEventListener("click", (event) => {
  const open = event.target.closest("[data-open]");
  if (open) {
    selectedUrl = open.dataset.open;
    document.querySelector('[data-view="today"]').click();
    render();
    return;
  }
  const button = event.target.closest("[data-toggle]");
  if (button) {
    const key = button.dataset.toggle,
      url = button.dataset.url;
    if (!["read", "saved"].includes(key) || !M.safeLink(url)) return;
    prefs[key][url] = !prefs[key][url];
    persistPrefs();
    const scroll = window.scrollY;
    render();
    window.scrollTo(0, scroll);
    return;
  }
  if (event.target.closest("#font-size")) {
    prefs.font = { 16: 18, 18: 20, 20: 16 }[prefs.font];
    persistPrefs();
    document.documentElement.style.setProperty("--reading", prefs.font + "px");
    const button = $("font-size");
    button.textContent = "Aa " + prefs.font;
    button.setAttribute(
      "aria-label",
      "调整导读字号，当前 " + prefs.font + " 像素",
    );
  }
});
document.querySelectorAll("[data-view]").forEach((button) =>
  button.addEventListener("click", () => {
    activeView = button.dataset.view;
    document.querySelectorAll("[data-view]").forEach((b) => {
      const selected = b.dataset.view === activeView;
      b.classList.toggle("active", selected);
      if (selected) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    ["today", "library", "about"].forEach(
      (v) => ($("view-" + v).hidden = v !== activeView),
    );
    window.scrollTo(0, 0);
  }),
);
document.querySelectorAll("[data-filter]").forEach((button) =>
  button.addEventListener("click", () => {
    filter = button.dataset.filter;
    document
      .querySelectorAll("[data-filter]")
      .forEach((b) =>
        b.classList.toggle("selected", b.dataset.filter === filter),
      );
    renderLibrary();
  }),
);
$("refresh").addEventListener("click", () => sync(true));
$("back-today").addEventListener("click", () => {
  selectedUrl = null;
  render();
  window.scrollTo(0, 0);
});
function showInstall() {
  const secure = window.isSecureContext,
    standalone =
      window.matchMedia("(display-mode: standalone)").matches ||
      navigator.standalone;
  $("install-message").textContent = standalone
    ? "已经以主屏幕应用形式打开。首次联网加载后，断网仍可查看已缓存的导读。"
    : (!secure
        ? "当前是本地 HTTP 预览，不能启用完整离线安装。发布到 HTTPS 网址后，再用手机浏览器打开。\n\n"
        : "") +
      "iPhone：在 Safari 中打开 → 分享按钮 → 添加到主屏幕。\n\nAndroid：在 Chrome 或 Edge 中打开 → 浏览器菜单 → 安装应用／添加到主屏幕。\n\n首次安装需要联网；微信等内置浏览器中，请先选“在浏览器打开”。";
  $("native-install").hidden = !installPrompt;
  $("install-dialog").showModal();
}
$("install").addEventListener("click", showInstall);
$("install-again").addEventListener("click", showInstall);
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  installPrompt = event;
  $("native-install").hidden = false;
});
$("native-install").addEventListener("click", async () => {
  if (!installPrompt) return;
  await installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  $("native-install").hidden = true;
});
$("export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(prefs, null, 2)], {
      type: "application/json",
    }),
    url = URL.createObjectURL(blob),
    anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "agent-daily-reading-records.json";
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  toast("已请求下载记录。手机浏览器通常保存到“下载”或“文件”。");
});
$("import").addEventListener("change", async (event) => {
  const file = event.target.files?.[0];
  if (!file) return;
  try {
    if (file.size > 3000000) throw new Error("文件太大");
    const incoming = validPrefs(JSON.parse(await file.text()));
    prefs = {
      version: 1,
      font: incoming.font,
      read: { ...prefs.read, ...incoming.read },
      saved: { ...prefs.saved, ...incoming.saved },
    };
    persistPrefs();
    render();
    toast("记录已合并到这台设备");
  } catch {
    toast("导入失败，请选择从本程序导出的 JSON 记录");
  } finally {
    event.target.value = "";
  }
});
window.addEventListener("online", () => sync());
window.addEventListener("offline", () =>
  network("设备已离线 · 仍可阅读已保存的导读和摘录", "offline"),
);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") sync();
});
render();
if (feed) network("已载入本机内容，正在检查新推荐…");
sync();
setInterval(
  () => {
    if (document.visibilityState === "visible") sync();
  },
  5 * 60 * 1000,
);
if ("serviceWorker" in navigator && window.isSecureContext) {
  navigator.serviceWorker
    .register("./sw.js")
    .then(() => navigator.serviceWorker.ready)
    .then(
      () =>
        ($("offline-capability").textContent =
          "离线阅读已准备好：断网后可重新打开此应用查看已缓存的导读。原文全文未离线保存，没有网络时不会生成新推荐。"),
    )
    .catch(
      () =>
        ($("offline-capability").textContent =
          "此浏览器未能启用离线页面缓存。可以联网阅读；请尝试 Safari、Chrome 或 Edge。"),
    );
}
