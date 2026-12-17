---
name: playwright-human-cursor
description: Add or improve a visible mouse cursor in Playwright tests, including curved, natural movement that still uses real Playwright mouse input.
---

# Playwright Human Cursor

Use this skill when a Playwright journey needs a visible arrow that follows the mouse, or when straight-line cursor travel should look more natural.

## Project implementation

In this project, reuse `tests/e2e/cursor_helper.js` and keep `PLAYWRIGHT_GUIDE.md` in sync. The helper provides:

- `installMousePointer(page)`: injects the SVG arrow and click ring before page scripts run, then tracks actual `mousemove`, `mousedown`, and `mouseup` events.
- `moveMouseAlongCurve(page, x, y, options)`: moves through a cubic Bézier path with mild perpendicular bend and smooth acceleration/deceleration.
- `moveAndClick(page, target)` and `moveAndFill(page, target, value)`: scroll to a real locator, move the pointer visibly, then perform the interaction.

Import and install the shared helper once per test page:

```js
import { installMousePointer, moveAndClick, moveAndFill } from './cursor_helper.js';

test('uses the visible cursor for the journey', async ({ page }) => {
  await installMousePointer(page);
  await page.goto('/');
  await moveAndFill(page, 'input[name="event_name"]', 'Meu Evento');
  await moveAndClick(page, 'button:has-text("Salvar")');
});
```

## Movement behavior

For a curved path, derive a normalized perpendicular vector from start to target, offset two cubic Bézier control points by a small fraction of the travel distance, and sample the curve at evenly spaced eased progress values. Send each sample through `page.mouse.move(x, y, { steps: 1 })`; do not move the visual DOM arrow independently or synthesize DOM mouse events. This keeps the displayed arrow aligned with the browser input and preserves trusted hover and click behavior.

Keep curvature and point count modest. The project defaults (`steps: 18`, `curvature: 0.14`) make the path visible without making every action needlessly slow. Preserve an option for exact straight movement when a test genuinely depends on it.

The click helper should move to the locator's visible center, then use `page.mouse.down()` and `page.mouse.up()` at that point so the event stream stays aligned with the arrow. The fill helper should move to the field and use Playwright's locator `fill()` for text entry. Keep locator-based fallback behavior when the target has no bounding box.

## Validation

Check JavaScript syntax and run the focused Playwright journey when the local application is available. Run the full suite once at the end of the flow; if the equivalent full Playwright suite already passed after the last code or test change, reuse that evidence instead of running it again through `looper test`. Confirm that hover, click, and field focus still target the same elements and that no direct database or artificial HTTP shortcuts were added to UI tests.
