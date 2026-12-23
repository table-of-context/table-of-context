import { test, expect } from '../fixtures/browser.mjs'
import { uxCatalogue } from '../fixtures/ux-regression.mjs'

test('Product cards use the About heading typography across the overview and linked records', async ({
  page,
}) => {
  // Include a pending review so both reference titles are visible without starting a review.
  await uxCatalogue(page)
  await page.route('**/api/data-products/1/reviews**', (route) =>
    route.fulfill({
      json: { latest_submission: { id: 1, status: 'queued' }, latest_completed: null },
    }),
  )
  await page.goto('/#products/1')
  const panel = page.getByRole('tabpanel')
  const about = panel.getByRole('heading', { name: 'About this data product' })
  await expect(about).toBeVisible()

  // Compare rendered fonts so changes in nested cards or the comment count cannot drift unnoticed.
  const typography = (element) => {
    const { fontFamily, fontSize, fontWeight, lineHeight, color } = getComputedStyle(element)
    return { fontFamily, fontSize, fontWeight, lineHeight, color }
  }
  const reference = await about.evaluate(typography)
  await expect(panel.getByRole('heading', { name: 'Data Product review' })).toBeVisible()
  await expect(panel.locator('.comments-section .detail-card__title')).toBeVisible()
  for (const title of await panel.locator('h2:visible').all()) {
    expect(await title.evaluate(typography), await title.innerText()).toEqual(reference)
  }

  // Linked records replace the overview with a single card.
  for (const name of ['Data assets', 'Business terms', 'Data use contracts', 'Releases']) {
    await page.getByRole('tab', { name, exact: true }).click()
    const heading = panel.getByRole('heading', { level: 2, name }).first()
    await expect(heading).toHaveClass(/detail-card__title/)
    await expect(heading).toBeVisible()
    expect(await heading.evaluate(typography), name).toEqual(reference)
  }
})
