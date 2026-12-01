const { test, expect } = require("@playwright/test");
const snapshot = require("../site/daily.json");

test("a page left open across midnight stops calling yesterday today", async ({
  page,
}) => {
  const day = snapshot.history[0].recommended_on;
  const before = new Date(day + "T15:59:00Z");
  const next = new Date(Date.parse(day + "T00:00:00Z") + 86400000)
    .toISOString()
    .slice(0, 10);
  await page.clock.install({ time: before });
  await page.goto("./");
  await expect(page.locator(".cover .eyebrow")).toContainText("今日精选");
  await page.clock.fastForward("06:00");
  await page.getByRole("button", { name: "检查更新" }).click();
  await expect(page.locator(".cover .eyebrow")).toContainText("非今日更新");
  await expect(page.locator("#day-label")).toContainText(
    next.replaceAll("-", "."),
  );
});

test("phone navigation, article link, read and saved persist after reload", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("./");
  await expect(page.locator(".cover h2")).not.toBeEmpty();
  await expect(page.locator("#network")).toContainText(/同步|已连接/);
  const original = page.getByRole("link", { name: "阅读原文" });
  await expect(original).toHaveAttribute("href", /^https:\/\//);
  await page.getByRole("button", { name: "收藏文章", exact: true }).click();
  await page.getByRole("button", { name: "标记为已读", exact: true }).click();
  await page.reload();
  await expect(
    page.getByRole("button", { name: "取消收藏", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(
    page.getByRole("button", { name: "取消已读", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-view="library"]').click();
  await page.locator('[data-filter="saved"]').click();
  await expect(page.locator(".library-card")).toHaveCount(1);
  await page.getByRole("button", { name: "查看缓存导读" }).click();
  await expect(page.locator(".chapter.green")).toBeVisible();
  await page.locator("#back-today").click();
  await page.locator("#font-size").click();
  await expect(page.locator("#font-size")).toHaveText("Aa 18");
  await page.reload();
  await expect(page.locator("#font-size")).toHaveText("Aa 18");
  expect(errors).toEqual([]);
});

test("cached app reopens offline and older library guides remain readable", async ({
  page,
  context,
}) => {
  await page.goto("./");
  await expect(page.locator("#network")).toContainText(/同步|已连接/);
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (!navigator.serviceWorker.controller)
      await new Promise((resolve) =>
        navigator.serviceWorker.addEventListener("controllerchange", resolve, {
          once: true,
        }),
      );
  });
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator(".cover h2")).not.toBeEmpty();
  await expect(page.locator("#network")).toContainText("缓存");
  await page.locator('[data-view="library"]').click();
  const cards = page.locator(".library-card");
  expect(await cards.count()).toBeGreaterThan(1);
  await cards.last().getByRole("button", { name: "查看缓存导读" }).click();
  await expect(page.locator(".cover .eyebrow")).toContainText("非今日更新");
  await expect(page.locator(".chapter.green p").first()).not.toBeEmpty();
});

test("export, import and malformed import preserve usable records", async ({
  page,
}) => {
  await page.goto("./");
  await page.getByRole("button", { name: "收藏文章", exact: true }).click();
  await page.locator('[data-view="about"]').click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出记录" }).click();
  const download = await downloadPromise;
  const stream = await download.createReadStream();
  const chunks = [];
  for await (const chunk of stream) chunks.push(chunk);
  const record = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  expect(Object.values(record.saved)).toContain(true);
  record.font = 20;
  await page.locator("#import").setInputFiles({
    name: "reading.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(record)),
  });
  await expect(page.locator("#toast")).toContainText("已合并");
  await page.locator("#import").setInputFiles({
    name: "bad.json",
    mimeType: "application/json",
    buffer: Buffer.from("{bad json"),
  });
  await expect(page.locator("#toast")).toContainText("导入失败");
  await page.locator('[data-view="today"]').click();
  await expect(page.locator("#font-size")).toHaveText("Aa 20");
  await expect(
    page.getByRole("button", { name: "取消收藏", exact: true }),
  ).toBeVisible();
});

test("network failure retains content, install instructions work, no phone-width overflow", async ({
  page,
}) => {
  await page.route("**/daily.json*", (route) => route.abort());
  await page.goto("./");
  await expect(page.locator("#network")).toContainText("缓存");
  await expect(page.locator(".cover h2")).not.toBeEmpty();
  await page.getByRole("button", { name: "安装与使用说明" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.locator("#install-message")).toContainText("iPhone");
  await page.getByRole("button", { name: "知道了" }).click();
  for (const width of [320, 390, 768]) {
    await page.setViewportSize({ width, height: 844 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth,
    );
    expect(overflow, "Horizontal overflow at " + width).toBe(false);
  }
});
