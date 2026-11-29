import { defineConfig, devices } from "@playwright/test";

// Tests run against an already running stack (nginx + app + db + redis):
// `docker compose up` locally, a docker job in CI. There is no webServer here
// because the frontend cannot be tested without the backend.
const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:8080";
const isCI = Boolean(process.env.CI);

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: isCI,
  retries: isCI ? 1 : 0,
  workers: isCI ? 2 : undefined,
  reporter: isCI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL,
    locale: "en-US",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
