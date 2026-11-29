import { expect } from "@playwright/test";
import type { Locator, Page } from "@playwright/test";

export const PASSWORD = "secret123";

/** Each test uses its own user, so tests do not depend on each other. */
export function uniqueLogin(prefix = "e2e"): string {
  const rand = Math.random().toString(36).slice(2, 8);
  return `${prefix}-${Date.now().toString(36)}-${rand}`;
}

export const status = (page: Page): Locator =>
  page.getByRole("heading", { level: 1 });

export const crosses = (page: Page): Locator =>
  page.getByRole("button", { name: /: cross$/ });

export const noughts = (page: Page): Locator =>
  page.getByRole("button", { name: /: nought$/ });

/** Cell by row and column number, 1-based (as in the aria-label). */
export const cell = (page: Page, row: number, col: number): Locator =>
  page.getByRole("button", {
    name: new RegExp(`^Row ${row}, column ${col}:`),
  });

export async function fillCredentials(
  page: Page,
  login: string,
  password: string,
): Promise<void> {
  await page.getByLabel("Username").fill(login);
  await page.getByLabel("Password").fill(password);
}

export async function register(
  page: Page,
  login = uniqueLogin(),
  password = PASSWORD,
): Promise<string> {
  await page.goto("/");
  await page.getByRole("button", { name: "Sign up", exact: true }).click();
  await fillCredentials(page, login, password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("button", { name: "Play against the computer" }),
  ).toBeVisible();
  return login;
}

export async function logout(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
}

export async function startGame(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Play against the computer" }).click();
  await expect(status(page)).toHaveText("Your turn");
}

/** The player's move and the computer's reply (or the end of the game). */
export async function playMove(
  page: Page,
  row: number,
  col: number,
): Promise<void> {
  const before = await crosses(page).count();
  await cell(page, row, col).click();
  // The player's own move is drawn immediately, before the server replies.
  await expect(crosses(page)).toHaveCount(before + 1);
  // "Computer is thinking…" does not qualify: wait until the turn returns to
  // the player or the game ends.
  await expect(status(page)).toHaveText(FINISHED_OR_MY_TURN);
}

export const FINISHED = /^(Draw|The computer won|You won!)$/;
const FINISHED_OR_MY_TURN = /^(Your turn|Draw|The computer won|You won!)$/;

/** Plays the first free cell until the game ends. */
export async function playUntilFinished(page: Page): Promise<string> {
  // The player has at most five moves (X moves first, nine cells).
  for (let move = 0; move < 5; move++) {
    const before = await crosses(page).count();
    await page.locator("button.cell:enabled").first().click();
    await expect(crosses(page)).toHaveCount(before + 1);
    await expect(status(page)).toHaveText(FINISHED_OR_MY_TURN);

    const text = await status(page).innerText();
    if (FINISHED.test(text)) return text;
  }
  throw new Error("The game did not finish within the player's five moves");
}
