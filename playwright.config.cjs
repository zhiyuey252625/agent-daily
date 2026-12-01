const { defineConfig, devices } = require("@playwright/test");

module.exports = defineConfig({
  testDir: "./tests",
  testMatch: "*.browser.spec.js",
  fullyParallel: true,
  workers: 2,
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  use: {
    baseURL: process.env.READER_BASE_URL || "http://127.0.0.1:4173/site/",
    trace: "retain-on-failure",
  },
  webServer: process.env.READER_BASE_URL
    ? undefined
    : {
        command:
          (process.platform === "win32" ? "py -3" : "python3") +
          " preview.py --port 4173 --no-browser --project-path",
        url: "http://127.0.0.1:4173/site/",
        reuseExistingServer: !process.env.CI,
      },
  projects: [
    {
      name: "android-chromium",
      use: {
        ...devices["Pixel 7"],
        browserName: "chromium",
        ...(process.env.READER_CHROMIUM_CHANNEL
          ? { channel: process.env.READER_CHROMIUM_CHANNEL }
          : {}),
      },
    },
    {
      name: "iphone-webkit",
      use: { ...devices["iPhone 13"], browserName: "webkit" },
    },
  ],
});
