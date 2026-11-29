import { expect, test } from "@playwright/test";
import {
  PASSWORD,
  cell,
  fillCredentials,
  logout,
  register,
  status,
  uniqueLogin,
} from "./helpers.ts";

test.describe("sign up and log in", () => {
  test("a new user lands on the game screen", async ({ page }) => {
    const login = await register(page);

    await expect(page.getByText(login, { exact: true })).toBeVisible();
    await expect(status(page)).toHaveText("Start a game");
    // With no game yet, the board is empty and not playable.
    await expect(cell(page, 2, 2)).toBeDisabled();
    await expect(page.getByRole("button", { name: /: empty$/ })).toHaveCount(9);
  });

  test("the same credentials work after logging out", async ({ page }) => {
    const login = await register(page);
    await logout(page);

    await fillCredentials(page, login, PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(
      page.getByRole("button", { name: "Play against the computer" }),
    ).toBeVisible();
    await expect(page.getByText(login, { exact: true })).toBeVisible();
  });

  test("a wrong password shows an error", async ({ page }) => {
    const login = await register(page);
    await logout(page);

    await fillCredentials(page, login, "wrong-password");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page.getByRole("alert")).toHaveText(
      "Wrong username or password.",
    );
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  });

  test("an unknown username gets the same error", async ({ page }) => {
    await page.goto("/");

    await fillCredentials(page, uniqueLogin("nobody"), PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page.getByRole("alert")).toHaveText(
      "Wrong username or password.",
    );
  });

  test("signing up with a taken username is rejected", async ({ page }) => {
    const login = await register(page);
    await logout(page);

    await page.getByRole("button", { name: "Sign up", exact: true }).click();
    await fillCredentials(page, login, PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page.getByRole("alert")).toHaveText(
      "This username is already taken. Choose another.",
    );
  });

  test("the form validates length before sending", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: "Sign up", exact: true }).click();

    await fillCredentials(page, "ab", PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("alert")).toHaveText(
      "Username must be at least 3 characters.",
    );

    await fillCredentials(page, "abc", "12345");
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("alert")).toHaveText(
      "Password must be at least 6 characters.",
    );
  });

  test("empty fields are not submitted on login", async ({ page }) => {
    await page.goto("/");

    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page.getByRole("alert")).toHaveText(
      "Enter your username and password.",
    );
  });

  test("password guessing is blocked with a 429 response", async ({ page }) => {
    const login = await register(page);
    await logout(page);

    // The default limit is five attempts; allow some margin.
    let blocked = false;
    for (let attempt = 0; attempt < 8 && !blocked; attempt++) {
      await fillCredentials(page, login, `wrong-${attempt}`);
      const [response] = await Promise.all([
        page.waitForResponse((r) => r.url().endsWith("/auth/login")),
        page.getByRole("button", { name: "Sign in" }).click(),
      ]);
      await expect(page.getByRole("button", { name: "Sign in" })).toBeEnabled();
      blocked = response.status() === 429;
    }

    expect(blocked).toBe(true);
    await expect(page.getByRole("alert")).toContainText(
      "Too many failed login attempts.",
    );
  });
});

test.describe("session", () => {
  test("the user stays logged in after a reload", async ({ page }) => {
    const login = await register(page);

    await page.reload();

    await expect(page.getByText(login, { exact: true })).toBeVisible();
  });

  test("an expired accessToken is refreshed silently", async ({ page }) => {
    const login = await register(page);

    await page.evaluate(() => localStorage.setItem("ttt.access", "garbage"));
    await page.reload();

    await expect(page.getByText(login, { exact: true })).toBeVisible();
    // The refresh issued a new token pair.
    const access = await page.evaluate(() =>
      localStorage.getItem("ttt.access"),
    );
    expect(access).not.toBe("garbage");
  });

  test("invalid tokens return the user to the login form", async ({ page }) => {
    await register(page);

    await page.evaluate(() => {
      localStorage.setItem("ttt.access", "garbage");
      localStorage.setItem("ttt.refresh", "garbage");
    });
    await page.reload();

    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Play against the computer" }),
    ).toHaveCount(0);
  });
});
