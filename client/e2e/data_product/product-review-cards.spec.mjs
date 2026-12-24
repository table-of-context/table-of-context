import { test, expect } from '../fixtures/browser.mjs'
import { expectDetailCards } from '../fixtures/detail-cards.mjs'
import { uxCatalogue } from '../fixtures/ux-regression.mjs'
import { REVIEW_DIMENSIONS } from '../../src/services/dataProductReviews.ts'

// Use the same five dimensions as the saved assessment without starting a review.
const review = {
  id: 7,
  product_revision: '2026-10-12T10:00:00Z',
  product_status: 'published',
  published_version: '1.0',
  status: 'completed',
  average_score: 6,
  completed_at: '2026-10-12T11:00:00Z',
  dimensions_completed: 5,
  provisional: false,
}
const dimensions = REVIEW_DIMENSIONS.map(({ id, label }, index) => ({
  dimension: id,
  score: 2 + index * 2,
  motivation: label + ' assessment',
  confidence: 'high',
  provisional: false,
  criteria: [],
  evidence_gaps: [],
  suggested_improvements:
    index === 0
      ? ['Describe the intended business outcome.', 'Document how freshness is monitored.']
      : [],
}))
const scores = Object.fromEntries(
  dimensions.map(({ dimension, score, motivation, provisional }) => [
    dimension,
    { score, motivation, provisional },
  ]),
)

// Keep loading, failed, empty and completed reviews on the real detail route.
test('Review cards preserve their reading edges, disclosures and history', async ({
  page,
}, info) => {
  await uxCatalogue(page)
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  let failed = true
  let empty = false
  await page.route('**/api/data-products/1/reviews**', (route) => {
    if (failed) return route.fulfill({ status: 503, json: { detail: 'Unavailable' } })
    const selected = empty ? null : review
    return route.fulfill({
      json: {
        product_name: 'Customer analytics',
        product_revision: review.product_revision,
        latest_completed: selected,
        latest_submission: selected,
        selected,
        dimensions: empty ? [] : dimensions,
        history: empty ? [] : [{ ...review, scores }],
        total: empty ? 0 : 1,
        can_retry: false,
      },
    })
  })
  await page.goto('/#products/1/review')
  const cards = page.locator('.detail-card:visible')
  await expect(page.getByText('The review could not be loaded.')).toBeVisible()
  await expectDetailCards(cards, 1, 'Review unavailable')
  failed = false
  await page.getByRole('button', { name: 'Retry', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Agent review' })).toBeVisible()
  await expect(page.locator('.review-dimension')).toHaveCount(5)
  for (const theme of ['light', 'dark']) {
    await page.emulateMedia({ colorScheme: theme })
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
    for (const width of [1440, 1920, 768, 390]) {
      await page.setViewportSize({ width, height: width === 1920 ? 1080 : 900 })
      // Wait for the navigation to move excess links into More at the new viewport width.
      await page.waitForFunction(() => {
        const nav = document.querySelector('[data-navbar-ready]')
        return (
          nav?.dataset.navbarReady === 'true' &&
          Number(nav.dataset.navbarWidth) === nav.getBoundingClientRect().width
        )
      })
      await expectDetailCards(cards, 4, theme + ' review ' + width)
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
        width,
      )
      await page.screenshot({ path: info.outputPath(theme + '-' + width + '.png'), fullPage: true })
    }
  }
  // Inspect supporting evidence and dismiss the score explanation from the keyboard.
  await page.locator('.review-dimension summary').first().press('Enter')
  await expect(page.getByRole('heading', { name: 'Score explanation' })).toBeVisible()
  await page.locator('.history-score').first().focus()
  await expect(page.getByRole('tooltip')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('tooltip')).toBeHidden()
  empty = true
  await page.reload()
  await expect(page.getByText('No Data Product reviews are available yet.')).toBeVisible()
  await expectDetailCards(cards, 1, 'No reviews')
  expect(errors).toEqual([])
})
