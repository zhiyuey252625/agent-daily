const test = require("node:test");
const assert = require("node:assert/strict");
const M = require("../site/model.js");
const article = {
  title: "An agent article",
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
function payload() {
  return {
    version: 1,
    utc_offset_hours: 8,
    generated_at: "2026-11-30T01:00:00Z",
    history: [{ ...article }],
  };
}
test("Chinese editorial date changes at UTC 16:00", () => {
  assert.equal(
    M.dayAtOffset(8, Date.parse("2026-11-30T15:59:59Z")),
    "2026-11-30",
  );
  assert.equal(
    M.dayAtOffset(8, Date.parse("2026-11-30T16:00:00Z")),
    "2026-12-01",
  );
});
test("cached yesterday content cannot appear as a new daily recommendation", () => {
  const view = M.view(payload(), Date.parse("2026-12-01T03:00:00Z"));
  assert.equal(view.isToday, false);
  assert.equal(view.article.recommended_on, "2026-11-30");
});
test("today article is selected even when stale payload.article says something else", () => {
  const data = payload();
  data.article = { recommended_on: "2026-11-01" };
  const view = M.view(data, Date.parse("2026-11-30T03:00:00Z"));
  assert.equal(view.isToday, true);
  assert.equal(view.article.url, article.url);
});
test("reject dangerous and spoofed original article links", () => {
  for (const url of [
    "javascript:alert(1)",
    "https://evil.test",
    "https://openai.com.evil.test",
    "https://openai.com@evil.test",
    "http://openai.com",
  ]) {
    assert.equal(M.safeLink(url), null);
    const data = payload();
    data.history[0].url = url;
    assert.throws(() => M.validate(data));
  }
});
test("long, malformed or incompatible feeds are rejected before caching", () => {
  for (const mutation of [
    (d) => (d.version = 99),
    (d) => (d.utc_offset_hours = 99),
    (d) => (d.history[0].reading_minutes = 100),
    (d) => (d.history[0].topics = null),
    (d) => (d.history[0].excerpt = null),
  ]) {
    const data = payload();
    mutation(data);
    assert.throws(() => M.validate(data));
  }
});
test("a stale offline bootstrap cannot overwrite a newer saved feed", () => {
  const old = payload(),
    recent = { ...payload(), generated_at: "2026-12-02T01:00:00Z" };
  assert.equal(M.preferred(recent, old), recent);
  assert.equal(M.preferred(old, recent), recent);
});
test("empty feed is a valid unavailable state", () => {
  const data = payload();
  data.history = [];
  M.validate(data);
  assert.equal(M.view(data).article, null);
});
