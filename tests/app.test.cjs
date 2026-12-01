const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const model = require("../site/model.js");
const article = {
  title: "<script>malicious title</script>",
  url: "https://huggingface.co/blog/example",
  published: "2026-11-29",
  recommended_on: "2026-11-30",
  publisher: "Hugging Face",
  kind: "Official",
  reading_minutes: 5,
  topics: ["Agent"],
  guide: "Guide",
  question: "Question",
  exercise: "Exercise",
  excerpt: "Excerpt",
  why: "Why",
};
const payload = {
  version: 1,
  utc_offset_hours: 8,
  generated_at: "2026-11-30T01:00:00Z",
  history: [article],
  sources: [],
};

function harness({ offline = false } = {}) {
  const elements = new Map(),
    listeners = new Map(),
    stored = new Map();
  function element(id) {
    if (!elements.has(id))
      elements.set(id, {
        innerHTML: "",
        textContent: "",
        hidden: false,
        disabled: false,
        dataset: {},
        className: "",
        classList: { add() {}, remove() {}, toggle() {} },
        addEventListener() {},
        setAttribute() {},
        removeAttribute() {},
        showModal() {},
      });
    return elements.get(id);
  }
  const document = {
    getElementById: element,
    querySelectorAll: () => [],
    documentElement: { style: { setProperty() {} } },
    visibilityState: "visible",
    addEventListener: (key, handler) => listeners.set(key, handler),
  };
  const context = {
    ReaderModel: model,
    AGENT_DAILY_BOOTSTRAP: payload,
    document,
    localStorage: {
      getItem: (k) => stored.get(k) ?? null,
      setItem: (k, v) => stored.set(k, v),
    },
    navigator: {},
    window: {
      isSecureContext: false,
      addEventListener() {},
      scrollY: 0,
      scrollTo() {},
      matchMedia: () => ({ matches: false }),
    },
    setTimeout: () => 1,
    clearTimeout() {},
    setInterval() {},
    Date,
    URL,
    AbortController,
    Blob,
    console,
    fetch: async () => {
      if (offline) throw new Error("offline");
      return { ok: true, text: async () => JSON.stringify(payload) };
    },
  };
  vm.createContext(context);
  vm.runInContext(
    fs.readFileSync(path.join(__dirname, "../site/app.js"), "utf8"),
    context,
  );
  return { elements, listeners, stored, context };
}
async function settle() {
  await new Promise((resolve) => setImmediate(resolve));
}

test("the real UI script renders escaped content and preserves cached reading when offline", async () => {
  const h = harness({ offline: true });
  await settle();
  const content = h.elements.get("article").innerHTML;
  assert.match(content, /&lt;script&gt;malicious title&lt;\/script&gt;/);
  assert.doesNotMatch(content, /<script>malicious/);
  assert.match(h.elements.get("network").textContent, /本机缓存/);
});
test("tapping read in the real script persists locally without a server mutation", async () => {
  const h = harness();
  await settle();
  const button = { dataset: { toggle: "read", url: article.url } };
  h.listeners.get("click")({
    target: {
      closest: (selector) => (selector === "[data-toggle]" ? button : null),
    },
  });
  const prefs = JSON.parse(h.stored.get("agent-daily.preferences.v1"));
  assert.equal(prefs.read[article.url], true);
  assert.match(h.elements.get("article").innerHTML, /取消已读/);
  assert.ok(h.stored.has("agent-daily.feed.v1"));
});
test("actual service worker returns the shell offline and leaves daily JSON uncached", async () => {
  const handlers = new Map();
  const cached = new Response("<html>offline shell</html>");
  const context = {
    URL,
    Response,
    self: {
      location: {
        href: "https://example.test/agent-daily/sw.js",
        origin: "https://example.test",
      },
      addEventListener: (key, fn) => handlers.set(key, fn),
    },
    caches: {
      match: async (request) =>
        request === "./index.html" ? cached : undefined,
    },
    fetch: async () => {
      throw new Error("offline");
    },
  };
  vm.createContext(context);
  vm.runInContext(
    fs.readFileSync(path.join(__dirname, "../site/sw.js"), "utf8"),
    context,
  );
  let result;
  handlers.get("fetch")({
    request: {
      url: "https://example.test/agent-daily/",
      method: "GET",
      mode: "navigate",
    },
    respondWith: (promise) => (result = promise),
  });
  assert.equal(await (await result).text(), "<html>offline shell</html>");
  let intercepted = false;
  handlers.get("fetch")({
    request: {
      url: "https://example.test/agent-daily/daily.json?t=1",
      method: "GET",
    },
    respondWith: () => (intercepted = true),
  });
  assert.equal(intercepted, false);
});
