import { expect, test } from "@playwright/test";
import {
  FINISHED,
  cell,
  crosses,
  noughts,
  playMove,
  playUntilFinished,
  register,
  startGame,
  status,
} from "./helpers.ts";

test.describe("game against the computer", () => {
  test.beforeEach(async ({ page }) => {
    await register(page);
  });

  test("a new game starts with an empty board", async ({ page }) => {
    await startGame(page);

    await expect(page.getByRole("button", { name: /: empty$/ })).toHaveCount(9);
    await expect(cell(page, 1, 1)).toBeEnabled();
    await expect(page.getByRole("button", { name: "New game" })).toBeVisible();
  });

  test("the computer replies with a nought", async ({ page }) => {
    await startGame(page);

    await playMove(page, 2, 2);

    await expect(crosses(page)).toHaveCount(1);
    await expect(noughts(page)).toHaveCount(1);
    await expect(status(page)).toHaveText("Your turn");
    // An occupied cell is no longer available.
    await expect(cell(page, 2, 2)).toBeDisabled();
  });

  test("the game resumes after a page reload", async ({ page }) => {
    await startGame(page);
    await playMove(page, 1, 1);

    await page.reload();

    await expect(crosses(page)).toHaveCount(1);
    await expect(noughts(page)).toHaveCount(1);
    await expect(status(page)).toHaveText("Your turn");
  });

  test("a game plays to the end and the computer never loses", async ({
    page,
  }) => {
    await startGame(page);

    const result = await playUntilFinished(page);

    // Minimax never loses: the result is a draw or a computer win.
    expect(result).toMatch(/^(Draw|The computer won)$/);
    await expect(status(page)).toHaveText(FINISHED);
    // Once the game is over, no cell can be played.
    await expect(page.locator("button.cell:enabled")).toHaveCount(0);
  });

  test('"New game" starts with a clean board', async ({ page }) => {
    await startGame(page);
    await playMove(page, 2, 2);

    await page.getByRole("button", { name: "New game" }).click();

    await expect(status(page)).toHaveText("Your turn");
    await expect(page.getByRole("button", { name: /: empty$/ })).toHaveCount(9);
    await expect(crosses(page)).toHaveCount(0);
    await expect(noughts(page)).toHaveCount(0);
  });

  test("a new game can be started after one ends", async ({ page }) => {
    await startGame(page);
    await playUntilFinished(page);

    await page.getByRole("button", { name: "New game" }).click();

    await expect(status(page)).toHaveText("Your turn");
    await expect(cell(page, 1, 1)).toBeEnabled();
  });
});
