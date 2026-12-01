(function (root) {
  "use strict";
  const HOSTS = new Set([
    "huggingface.co",
    "openai.com",
    "www.openai.com",
    "research.google",
    "www.microsoft.com",
    "microsoft.com",
  ]);
  function safeLink(value) {
    try {
      const u = new URL(value);
      return u.protocol === "https:" &&
        HOSTS.has(u.hostname) &&
        !u.username &&
        !u.password &&
        !u.port
        ? u.href
        : null;
    } catch {
      return null;
    }
  }
  function dayAtOffset(offset = 8, now = Date.now()) {
    return new Date(now + offset * 3600000).toISOString().slice(0, 10);
  }
  function validArticle(a) {
    return (
      a &&
      typeof a.title === "string" &&
      a.title.length <= 1000 &&
      safeLink(a.url) &&
      /^\d{4}-\d{2}-\d{2}$/.test(a.published) &&
      /^\d{4}-\d{2}-\d{2}$/.test(a.recommended_on) &&
      [
        "guide",
        "question",
        "exercise",
        "excerpt",
        "why",
        "publisher",
        "kind",
      ].every((k) => typeof a[k] === "string" && a[k].length < 15000) &&
      Array.isArray(a.topics) &&
      a.topics.length > 0 &&
      a.topics.every((t) => typeof t === "string") &&
      Number.isFinite(a.reading_minutes) &&
      a.reading_minutes > 0 &&
      a.reading_minutes <= 15
    );
  }
  function validate(data) {
    if (
      !data ||
      data.version !== 1 ||
      !Array.isArray(data.history) ||
      data.history.length > 180 ||
      !data.history.every(validArticle) ||
      !Number.isFinite(data.utc_offset_hours) ||
      Math.abs(data.utc_offset_hours) > 14 ||
      typeof data.generated_at !== "string" ||
      !Number.isFinite(Date.parse(data.generated_at))
    )
      throw new Error("文章数据格式不正确");
    if (
      data.sources !== undefined &&
      (!Array.isArray(data.sources) ||
        data.sources.length > 10 ||
        !data.sources.every(
          (s) =>
            s &&
            ["name", "kind", "note"].every((k) => typeof s[k] === "string") &&
            safeLink(s.home),
        ))
    )
      throw new Error("来源数据格式不正确");
    return data;
  }
  function view(data, now = Date.now()) {
    const today = dayAtOffset(data.utc_offset_hours, now);
    const current = data.history.find((a) => a.recommended_on === today);
    return {
      today,
      article: current || data.history[0] || null,
      isToday: Boolean(current),
    };
  }
  function preferred(saved, seed) {
    if (!saved) return seed;
    if (!seed) return saved;
    return Date.parse(saved.generated_at) >= Date.parse(seed.generated_at)
      ? saved
      : seed;
  }
  const model = { safeLink, dayAtOffset, validate, view, preferred };
  root.ReaderModel = model;
  if (typeof module !== "undefined" && module.exports) module.exports = model;
})(globalThis);
