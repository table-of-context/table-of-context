import { expectDetailCards } from '../fixtures/detail-cards.mjs'
import { test, expect } from '../fixtures/browser.mjs'

// Measure the actual content edges so default paragraph margins cannot add a second inset.
async function checkCard(card) {
  const edges = await card.evaluate((element) => {
    const frame = element.getBoundingClientRect()
    const header = element.querySelector('header').getBoundingClientRect()
    const body = element.querySelector('.detail-card__body')
    const first = body.firstElementChild.getBoundingClientRect()
    const last = body.lastElementChild.getBoundingClientRect()
    const footer = element.querySelector('.detail-card__footer')?.getBoundingClientRect()
    return {
      groupGap: body.children.length === 2 ? last.top - first.bottom : null,
      top: header.top - frame.top - element.clientTop,
      left: first.left - frame.left - element.clientLeft,
      right: frame.right - first.right - element.clientLeft,
      gap: first.top - header.bottom,
      bottom: frame.bottom - (footer?.height ? footer.bottom : last.bottom) - element.clientTop,
      footerGap: footer?.height ? footer.top - last.bottom : null,
    }
  })
  expect(edges).toMatchObject({ top: 16, left: 16, right: 16, gap: 12, bottom: 16 })
  if (edges.groupGap !== null) expect(edges.groupGap).toBe(12)
  if (edges.footerGap !== null) expect(edges.footerGap).toBe(12)
  const title = card.getByRole('heading')
  // Resolve theme colors from the page so presets can change without rewriting these tests.
  const reference = await card
    .page()
    .locator('h1')
    .evaluate((heading) => {
      const { color, fontFamily } = getComputedStyle(heading)
      return { color, fontFamily }
    })
  await expect(title).toHaveCSS('font-family', reference.fontFamily)
  await expect(title).toHaveCSS('color', reference.color)
  await expect(card).toHaveCSS('font-size', '16px')
  await expect(card).toHaveCSS('line-height', '24px')
  await expect(title).toHaveCSS('font-size', '19px')
  await expect(title).toHaveCSS('font-weight', '600')
  await expect(title).toHaveCSS('line-height', '25.65px')
  await expect(card).toHaveCSS('border-radius', '12px')
}

for (const theme of ['light', 'dark']) {
  test(`Detail card geometry and controls in ${theme} mode`, async ({ page }, testInfo) => {
    await page.goto('/e2e/fixtures/detail-cards.html')
    await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
    const plain = page.getByRole('region', { name: 'Description' })
    const rich = page.getByRole('region', { name: 'Ownership and responsibilities' })
    const assets = page.getByRole('region', { name: 'Linked assets' })
    await expect(assets.getByRole('status')).toBeVisible()
    await expect(rich.getByRole('button', { name: 'Edit' })).toBeDisabled()

    // A tall action or a wrapped title must leave the icon and the body on the same left edge.
    for (const width of [1440, 768, 390, 320]) {
      await page.setViewportSize({ width, height: 900 })
      for (const card of [plain, rich, assets]) await checkCard(card)
      const title = await rich.getByRole('heading').boundingBox()
      const icon = await rich.locator('svg').boundingBox()
      const body = await rich.getByText('Data product owner').boundingBox()
      const action = await rich.getByRole('button', { name: 'Refresh assets' }).boundingBox()
      const description = await rich
        .getByText('Accountability for this data product.')
        .boundingBox()
      const titleRow = await rich.locator('.detail-card__title-row').boundingBox()
      expect(description.y - titleRow.y - titleRow.height).toBe(4)
      expect(description.x).toBe(title.x)
      expect(icon.y + icon.height / 2 - title.y).toBeCloseTo(25.65 / 2, 1)
      if (width === 320) expect(title.height).toBeGreaterThan(26)
      expect(icon.width).toBe(20)
      expect(icon.height).toBe(20)
      expect(icon.x).toBe(body.x)
      expect(title.x - icon.x - icon.width).toBe(8)
      expect(title.y - (await rich.boundingBox()).y).toBe(17)
      expect(
        (await plain.getByRole('heading').boundingBox()).y - (await plain.boundingBox()).y,
      ).toBe(17)
      if (width <= 390) expect(action.y).toBeGreaterThanOrEqual(title.y + title.height)
      else expect(action.y).toBe(title.y)
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
        true,
      )
      await page.screenshot({
        path: testInfo.outputPath(`cards-${width}-${theme}.png`),
        fullPage: true,
      })
    }

    // Exercise keyboard activation and conditional footer removal without moving the card title.
    const refresh = rich.getByRole('button', { name: 'Refresh assets' })
    await refresh.hover()
    await page.keyboard.press('Tab')
    await expect(refresh).toBeFocused()
    await expect(refresh).toHaveCSS('outline-style', 'solid')
    await page.keyboard.press('Enter')
    await expect(assets.getByText('No linked assets.')).toBeVisible()
    await checkCard(assets)
    await assets.getByRole('button', { name: 'Reload' }).click()
    await expect(assets.getByRole('alert')).toBeVisible()
    await checkCard(assets)
    await assets.getByRole('button', { name: 'Retry' }).click()
    await expect(assets.getByText(/customer_account/)).toBeVisible()
    await checkCard(assets)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  })
}

// A sidebar can be narrow even when the viewport is wide. Exercise both arrangements in one card.
for (const theme of ['light', 'dark']) {
  test('Fact groups respond to card width in ' + theme, async ({ page }) => {
    await page.goto('/e2e/fixtures/detail-cards.html')
    await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
    const card = page.getByRole('region', { name: 'Publication facts' })
    await expect(card).toBeVisible()
    for (const width of [640, 270]) {
      await card.evaluate((element, size) => (element.style.width = size + 'px'), width)
      await expectDetailCards(card, 1, theme + ' ' + width, { facts: true })
      const link = card.getByRole('link')
      await link.focus()
      await expect(link).toBeFocused()
      await expect(link).toHaveCSS('outline-style', 'solid')
      const grid = card.locator('.detail-facts--grid > div')
      const [first, second] = await grid.evaluateAll((nodes) =>
        nodes.map((node) => node.getBoundingClientRect().top),
      )
      if (width === 640) expect(first).toBe(second)
      else expect(second).toBeGreaterThan(first)

      // Expanding reading text must keep the last line inside the card and preserve the fact grid.
      const summary = card.locator('summary')
      await summary.focus()
      await summary.press('Enter')
      const prose = card.locator('p.description-preview__full')
      await expect(prose).toBeVisible()
      await expect(prose).toHaveCSS('font-size', '16px')
      await expect(prose).toHaveCSS('line-height', '24px')
      await expectDetailCards(card, 1, theme + ' expanded ' + width, { facts: true })
      await summary.press('Enter')
      await expect(prose).toHaveCount(0)
    }
  })
}
