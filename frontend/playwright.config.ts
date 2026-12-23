/**
 * H7.2 / R06 — Playwright config.
 *
 *   - One baseURL, derived from E2E_BASE_URL (env var, never hardcoded).
 *   - 4 projects: desktop light, desktop dark, mobile light, mobile dark.
 *   - Automatically falls back to system Chrome/Edge when Playwright's
 *     bundled Chromium executable is absent on the host (while letting
 *     CI runners with `npx playwright install chromium` use Chromium).
 */

import fs from "node:fs";
import { chromium, defineConfig, devices } from "@playwright/test";

const PORT = process.env.PORT ?? "3000";
const BASE_URL = process.env.E2E_BASE_URL ?? `http://localhost:${PORT}`;

function resolveBrowserExecutablePath(): string | undefined {
  if (process.env.PLAYWRIGHT_EXECUTABLE_PATH) {
    return process.env.PLAYWRIGHT_EXECUTABLE_PATH;
  }
  try {
    const bundled = chromium.executablePath();
    if (bundled && fs.existsSync(bundled)) {
      return undefined; // Use Playwright's own bundled Chromium
    }
  } catch {
    // Fall through to system browser candidates
  }
  const candidates =
    process.platform === "win32"
      ? [
          "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
          "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
          "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
          "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
        ]
      : ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"];
  return candidates.find((p) => fs.existsSync(p));
}

const resolvedExecutablePath = resolveBrowserExecutablePath();

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: process.env.CI ? 1 : 1,
  reporter: process.env.CI ? [["list"], ["github"]] : "list",

  timeout: 30_000,
  expect: { timeout: 7_500 },

  use: {
    baseURL: BASE_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "off",
    headless: true,
    launchOptions: {
      ...(resolvedExecutablePath ? { executablePath: resolvedExecutablePath } : {}),
      args: ["--no-proxy-server"],
    },
  },

  outputDir: "../test-results/e2e",

  projects: [
    {
      name: "desktop-light",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        colorScheme: "light",
      },
      testMatch: /.*\.spec\.ts/,
    },
    {
      name: "desktop-dark",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        colorScheme: "dark",
      },
      testMatch: /.*\.spec\.ts/,
    },
    {
      name: "mobile-light",
      use: {
        ...devices["Pixel 7"],
        viewport: { width: 390, height: 844 },
        colorScheme: "light",
      },
      testMatch: /.*\.spec\.ts/,
    },
    {
      name: "mobile-dark",
      use: {
        ...devices["Pixel 7"],
        viewport: { width: 390, height: 844 },
        colorScheme: "dark",
      },
      testMatch: /.*\.spec\.ts/,
    },
  ],
});
