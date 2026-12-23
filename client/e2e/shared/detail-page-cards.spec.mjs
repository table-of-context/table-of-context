import records from '../fixtures/page-header-responses.json' with { type: 'json' }
import { expectCardReading, expectDetailCards } from '../fixtures/detail-cards.mjs'
import { test, expect } from '../fixtures/browser.mjs'
import { sourceOverview } from '../fixtures/sourceOverview.mjs'
import { orangeCatalogue } from '../fixtures/orange-theme.mjs'
import { catalogue } from '../fixtures/typography-catalogue.mjs'

// Check the actual record layouts, where legacy page styles can add a second inset.
for (const [route, heading, minimum, setup = orangeCatalogue] of [
  ['products/1', 'About this data product', 9],
  ['use-cases/2', 'Key information', 9],
  ['business-terms/242', 'Definition', 4],
  ['application-domains/1', /^Source systems/, 1],
  ['glossary/32', 'Ownership', 3],
  ['admin/technical-metadata/source-systems/1', 'About this source', 4, sourceOverview],
  ['domains/11', 'About this domain', 7],
  ['critical-data-elements/13', 'Business term definition', 12],
]) {
  test('Shared detail cards on ' + route, async ({ page }, testInfo) => {
    await setup(page)
    await page.goto('/#' + route)
    const cards = page.locator(
      '.detail-card:visible:not(.detail-card--embedded):not(details:not([open]))',
    )
    await expect(cards.getByRole('heading', { name: heading, exact: true })).toBeVisible()
    await page.evaluate(() => document.fonts.ready)
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: 1000 })
      for (const theme of ['light', 'dark']) {
        await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
        await expectDetailCards(cards, minimum, route + ' ' + width, {
          reading: ['products/1', 'use-cases/2', 'business-terms/242', 'domains/11'].includes(
            route,
          ),
          facts: !['application-domains/1', 'glossary/32'].includes(route),
        })
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
          width,
        )
        await page.screenshot({
          path: testInfo.outputPath(theme + '-' + width + '.png'),
          fullPage: true,
          animations: 'disabled',
        })
      }
    }
  })
}

test('Domain quality keeps the trend status separate from its label', async ({ page }) => {
  // The trend and the maturity sidebar have independent loading and availability states.
  await orangeCatalogue(page)
  await page.goto('/#domains/11')
  await page.getByRole('tab', { name: 'Data quality', exact: true }).click()
  const card = page.getByRole('region', { name: 'Data quality · Customer' })
  const trend = card.getByText('Quality score (30 days)')
  const status = card.getByText('Trend history unavailable')
  await expect(page.getByRole('complementary', { name: 'Data management maturity' })).toBeVisible()
  await expect(status).toBeVisible()
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 })
    const label = await trend.boundingBox()
    expect((await status.boundingBox()).y).toBeGreaterThan(label.y + label.height)
  }
})

test('Product widgets preserve actions and recovery inside their own cards', async ({ page }) => {
  // A failed tag request must leave discussion, classification and quality available.
  await orangeCatalogue(page)
  await page.route(
    '**/api/tags/entities/data_product/1?**',
    (route) => route.fulfill({ status: 503, json: { detail: 'Tags unavailable' } }),
    { times: 1 },
  )
  await page.goto('/#products/1')
  const comments = page.getByRole('region', { name: 'Comments', exact: true })
  const tags = page.getByRole('region', { name: 'Tags', exact: true })
  const classification = page.getByRole('region', { name: 'Data classification', exact: true })
  const quality = page.getByRole('article', { name: 'Data quality', exact: true })
  for (const card of [comments, tags, classification, quality]) {
    await expect(card).toHaveClass(/detail-card/)
    await expect(card.locator(':scope > .detail-card__header .detail-card__title')).toBeVisible()
  }
  await tags.getByRole('button', { name: 'Retry', exact: true }).click()
  await expect(tags.getByRole('alert')).toHaveCount(0)
  await tags.getByRole('button', { name: 'Manage tags' }).click()
  const dialog = page.getByRole('dialog', { name: 'Assign tags' })
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Cancel' }).click()
  // Closing the inline composer returns keyboard focus to the original action.
  const add = comments.getByRole('button', { name: 'Add comment', exact: true })
  await add.click()
  await expect(add).toBeDisabled()
  await expect(comments.locator('textarea')).toBeFocused()
  await comments.getByRole('button', { name: 'Cancel' }).click()
  await expect(add).toBeFocused()
  await classification.getByRole('button', { name: 'View inheritance' }).click()
  await expect(classification.getByRole('button', { name: 'Hide inheritance' })).toBeVisible()
  await quality.getByRole('button', { name: 'View quality details' }).click()
  // Shared body spacing must leave the native dialog centered in the viewport.
  const details = page.getByRole('dialog', { name: 'Data quality details' })
  await expect(details).toBeVisible()
  const bounds = await details.boundingBox()
  expect(bounds.y + bounds.height / 2).toBeCloseTo(page.viewportSize().height / 2, 0)
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('Glossary tab panels keep labelled cards and page navigation', async ({ page }, testInfo) => {
  // Secondary views retain the tab panel as a separate keyboard destination.
  await orangeCatalogue(page)
  await page.goto('/#glossary/32')
  for (const [tab, title] of [
    ['Relationships', 'Relationship types'],
    ['About', 'About this glossary'],
  ]) {
    await page.getByRole('tab', { name: tab, exact: true }).click()
    const card = page.getByRole('tabpanel').getByRole('region', { name: title, exact: true })
    await expect(card.locator('h2.detail-card__title')).toHaveText(title)
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 })
      await page.evaluate(
        (theme) => (document.documentElement.dataset.theme = theme),
        width === 390 ? 'dark' : 'light',
      )
      await expect(card).toHaveCSS('padding', '16px')
      await expect(card.locator('h2.detail-card__title')).toHaveCSS('font-size', '19px')
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
        width,
      )
      await page.screenshot({
        path: testInfo.outputPath(tab + '-' + width + '.png'),
        fullPage: true,
      })
    }
  }
})

test('Product term lists wrap names, preserve definitions and keep term navigation accessible', async ({
  page,
}, info) => {
  // A long catalogue name should not shift the definition or push actions off a phone screen.
  await orangeCatalogue(page)
  const terms = ['Customer', 'CustomerAccount'.repeat(10)].map((name, index) => ({
    id: index + 1,
    data_product_id: 1,
    business_term_id: 242 + index,
    business_term_name: name,
    business_term_definition: 'A customer holding a current account.',
    state: 'published',
    pending_retirement: false,
  }))
  await page.route('**/api/data-products/1/business-terms?**', (r) => r.fulfill({ json: terms }))
  await page.route('**/api/data-products/1/available-business-terms?**', (r) =>
    r.fulfill({ json: [] }),
  )
  await page.goto('/#products/1')
  await page.locator('#product-tab-business-terms').click()
  const card = page.locator('.business-term-links')
  await expect(card.getByRole('listitem')).toHaveCount(2)
  const first = card.getByRole('link', { name: 'Customer', exact: true })
  await expect(first).toHaveAttribute('href', '#business-terms/242')
  for (const [width, theme] of [
    [1440, 'light'],
    [768, 'dark'],
    [390, 'light'],
    [390, 'dark'],
  ]) {
    await page.setViewportSize({ width, height: 900 })
    await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
    await expectDetailCards(card, 1, 'Linked terms ' + width, { reading: true })
    await first.hover()
    await expect(first).toHaveCSS('text-decoration-line', 'underline')
    await first.focus()
    await page.keyboard.press('Tab')
    // A contributor reaches the current term's action before the next term.
    await expect(card.getByRole('button', { name: 'Propose removal' }).first()).toBeFocused()
    await page.keyboard.press('Tab')
    const next = card.getByRole('link').last()
    await expect(next).toBeFocused()
    await expect(next).toHaveCSS('outline-style', 'solid')
    await card.screenshot({ path: info.outputPath('terms-' + theme + '-' + width + '.png') })
  }
})

test('Reference definitions preserve local wording and the authoritative link', async ({
  page,
}, info) => {
  // Both panels use the same reading size, even when the local definition spans multiple lines.
  await orangeCatalogue(page)
  const term = records['GET /api/business-terms/242'].body
  const local = 'An employee in the banking division.\nInclude contracted staff.'
  const collection = { id: 40, name: 'Authoritative concepts' }
  await page.route('**/api/business-terms/242', (route) =>
    route.fulfill({
      json: {
        ...term,
        kind: 'business_object',
        is_imported: true,
        referenced_business_concept_id: 518,
        source_collection: collection,
        definition: local,
        reference_definition: local,
        original_definition: term.definition,
        authoritative_concept: {
          id: 518,
          name: term.name,
          definition: term.definition,
          collection,
          data_domain: { id: 12, name: 'People' },
          owner: { id: 2, display_name: 'Eva Source' },
          status: 'published',
          published_version: 3,
        },
        local_context: {
          collection: { id: term.glossary_id, name: 'Local concepts' },
          data_domain: { id: 10, name: 'Banking' },
          collection_owner: { id: 1, display_name: 'Alice Example' },
        },
      },
    }),
  )
  await page.goto('/#business-terms/242')
  const comparison = page.locator('.business-term-definition-comparison')
  await expect(comparison.locator('.detail-card__prose')).toHaveText([term.definition, local])
  await expect(comparison.getByRole('link', { name: 'View original item' })).toHaveAttribute(
    'href',
    '#business-terms/518',
  )
  for (const [width, theme] of [
    [1440, 'light'],
    [768, 'dark'],
    [390, 'dark'],
  ]) {
    await page.setViewportSize({ width, height: 900 })
    await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
    await expectCardReading(comparison, 'Reference ' + width)
    await expect(comparison.locator('.detail-card__prose').last()).toHaveCSS(
      'white-space',
      'pre-wrap',
    )
    expect(await comparison.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true)
    await comparison.screenshot({
      path: info.outputPath('comparison-' + theme + '-' + width + '.png'),
    })
  }
})

test('Domain quality keeps both inventory toolbars usable across the disclosure breakpoint', async ({
  page,
}, testInfo) => {
  // A Domain embeds the same inventories as the standalone quality pages in a narrower card.
  await catalogue(page)
  await page.goto('/#domains/11')
  await page.getByRole('tab', { name: 'Data quality', exact: true }).click()
  const panel = page.locator('.domain-quality-inventory .data-quality__filters')
  for (const [view, other] of [
    ['Assets', 'Checks'],
    ['Checks', 'Assets'],
  ]) {
    await expect(panel.getByRole('button', { name: new RegExp('^' + view) })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    // Switching inventories inside the Domain must not mount a second route frame.
    await expect(page.locator('[data-page-frame]')).toHaveCount(1)
    for (const width of [1920, 1440, 901, 900, 768, 390]) {
      await page.setViewportSize({ width, height: 900 })
      const trigger = panel.getByRole('button', { name: /^Filters/ })
      if (width <= 900) {
        await expect(trigger).toBeVisible()
        if ((await trigger.getAttribute('aria-expanded')) === 'false') await trigger.click()
      }
      // A collapsed or overflowing group can hide the last choice or reset action.
      await expect(panel.locator('select').last()).toBeVisible()
      await expect(panel.getByRole('button', { name: /Clear/ })).toBeVisible()
      await expect(panel).toHaveCSS('display', 'flex')
      expect(await panel.evaluate((el) => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1)
      if (view === 'Checks' && width === 390) {
        const last = await panel.locator('select').last().boundingBox()
        const first = await panel.locator('select').first().boundingBox()
        expect(last.width).toBeCloseTo(first.width, 0)
        await expect(panel.getByText('1 check in scope')).toBeVisible()
      }
      if (width === 390 || width === 1440) {
        for (const theme of ['light', 'dark']) {
          await page.evaluate((value) => (document.documentElement.dataset.theme = value), theme)
          await panel.screenshot({
            path: testInfo.outputPath(view + '-' + width + '-' + theme + '.png'),
          })
        }
      }
    }
    // Escape closes the choices without losing the visible search entry point.
    await panel.locator('select').last().focus()
    await page.keyboard.press('Escape')
    await expect(panel.getByRole('button', { name: /^Filters/ })).toBeFocused()
    await expect(panel.locator('input[type="search"]')).toBeVisible()
    await page.setViewportSize({ width: 1440, height: 900 })
    await panel.getByRole('button', { name: new RegExp('^' + other) }).click()
  }
})
