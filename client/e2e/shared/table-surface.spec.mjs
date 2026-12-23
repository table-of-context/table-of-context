import { test, expect } from '../fixtures/browser.mjs'
import { orangeCatalogue } from '../fixtures/orange-theme.mjs'
import { sourceOverview } from '../fixtures/sourceOverview.mjs'

// A surface supplies the only table. Every row must share its headers and local scroll area.
async function checkSurface(page, label, compact) {
  const region = page.getByRole('region', { name: label, exact: true })
  await expect(region).toHaveCount(1)
  await expect(region).toHaveAttribute('tabindex', '0')
  await expect(region.getByRole('table')).toHaveCount(1)
  const table = region.locator(':scope > table')
  const heading = table.getByRole('columnheader').first()
  const cell = table.locator('tbody td').first()
  await expect(cell).toBeVisible()
  await expect(heading).toHaveCSS('font-size', '12px')
  await expect(heading).toHaveCSS('font-weight', '600')
  // A wrapped heading may increase the row height without reducing its padding.
  const height = await heading.evaluate((node) => node.getBoundingClientRect().height)
  const minimum = compact ? 50 : 54
  if (page.viewportSize().width >= 1440) expect(height).toBe(minimum)
  else expect(height).toBeGreaterThanOrEqual(minimum)
  for (const item of [heading, cell])
    await expect(item).toHaveCSS('padding', compact ? '8px 16px' : '12px 16px')
  await expect(cell).toHaveCSS('font-size', '13px')
  // Short metadata stays centered beside multiline catalogue descriptions.
  await expect(cell).toHaveCSS('vertical-align', 'middle')
  const background = await region.evaluate((element) => getComputedStyle(element).backgroundColor)
  const tint = await table
    .locator('thead')
    .evaluate((element) => getComputedStyle(element).backgroundColor)
  expect(tint).not.toBe('rgba(0, 0, 0, 0)')
  expect(tint).not.toBe(background)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if (page.viewportSize().width === 390) {
    // Keyboard readers must be able to reach off-screen actions without panning the page.
    await region.focus()
    await region.press('ArrowRight')
    await expect.poll(() => region.evaluate((element) => element.scrollLeft)).toBeGreaterThan(0)
    await region.evaluate((element) => (element.scrollLeft = 0))
  }
  return table
}

for (const [route, label, compact] of [
  ['products', 'Data products table', false],
  ['business-terms', 'Business terms across public glossaries', true],
]) {
  test('Browse table density on ' + route, async ({ page }, info) => {
    await orangeCatalogue(page)
    await page.goto('/#' + route)
    for (const [width, theme] of [
      [1440, 'light'],
      [1920, 'dark'],
      [768, 'light'],
      [390, 'dark'],
    ]) {
      await page.setViewportSize({ width, height: width === 1920 ? 1080 : 900 })
      await page.emulateMedia({ colorScheme: theme })
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
      await checkSurface(page, label, compact)
      await page.screenshot({ path: info.outputPath(theme + '-' + width + '.png') })
    }
  })
}

for (const [width, theme] of [
  [1440, 'light'],
  [1920, 'dark'],
  [768, 'light'],
  [390, 'dark'],
  [390, 'light'],
]) {
  test('Scan request browsing and cancellation ' + width + ' ' + theme, async ({ page }, info) => {
    // The ninth request is the only one on the last page. Its history survives cancellation.
    await page.setViewportSize({ width, height: width === 1920 ? 1080 : 900 })
    await page.emulateMedia({ colorScheme: theme })
    await page.addInitScript(
      (value) => localStorage.setItem('table-of-context-appearance', value),
      theme,
    )
    await sourceOverview(page)
    const source = { id: 1, name: 'Customer warehouse' }
    let cancelled = false
    const writes = []
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    const now = '2026-11-21T13:00:00Z'
    const requests = Array.from({ length: 9 }, (_, index) => ({
      id: 109 - index,
      source_system_id: source.id,
      source_name: source.name,
      source_type: 'mysql',
      scope_label: 'customer_data.sales',
      trigger_type: 'api',
      requested_by: 'Finance service',
      status: 'queued',
      phase: 'queued',
      waiting_for_id: null,
      created_at: now,
      started_at: null,
      completed_at: null,
      can_cancel: true,
    }))
    await page.route('**/api/source-scan-queue**', (route) => {
      const url = new URL(route.request().url())
      if (url.pathname.endsWith('/sources')) return route.fulfill({ json: [source] })
      if (route.request().method() === 'POST') {
        writes.push(url.pathname)
        cancelled = true
        return route.fulfill({ json: { run_id: 101, source_system_id: 1, status: 'cancelled' } })
      }
      const offset = Number(url.searchParams.get('offset'))
      const limit = Number(url.searchParams.get('limit'))
      const rows = url.searchParams.get('search') ? [] : requests
      const items = rows
        .slice(offset, offset + limit)
        .map((row) =>
          cancelled && row.id === 101
            ? { ...row, status: 'cancelled', completed_at: now, can_cancel: false }
            : row,
        )
      return route.fulfill({
        json: {
          items,
          total: rows.length,
          selected_source: null,
          as_of: now,
          day_started_at: '2026-11-21T00:00:00Z',
          summary: {
            running: 0,
            queued: cancelled ? 8 : 9,
            succeeded_today: 0,
            cancelled_today: cancelled ? 1 : 0,
          },
        },
      })
    })
    await page.goto('/#admin/technical-metadata/scan-queue')
    const table = await checkSurface(page, 'Scan requests', true)
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
    // Keep summary labels inside their cards when tablet and phone layouts reflow.
    const cards = page.locator('.scan-queue-card')
    await expect(cards).toHaveCount(4)
    expect(
      await cards.evaluateAll((items) =>
        items.every(
          (card) =>
            card.lastElementChild.getBoundingClientRect().right <=
            card.getBoundingClientRect().right - parseFloat(getComputedStyle(card).paddingRight),
        ),
      ),
    ).toBe(true)
    await expect(table).toHaveCSS('min-width', '1120px')
    expect(await table.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true)
    await expect(table.getByRole('columnheader')).toHaveText([
      'Request',
      'Source system / Scope',
      'Trigger / Requested by',
      'Status',
      'Requested',
      'Duration / Waiting',
      'Actions',
    ])
    await expect(table.locator('tbody tr')).toHaveCount(8)
    const link = table.getByRole('link', { name: source.name }).first()
    await expect(link).toHaveAttribute('href', '#admin/technical-metadata/source-systems/1')
    await expect(link).toHaveCSS('font-weight', '600')
    await page.screenshot({ path: info.outputPath('queue.png'), fullPage: true })
    // Search applies to all requests and clearing the empty result restores the first page.
    await page.getByRole('searchbox', { name: 'Search scan requests' }).fill('missing')
    await expect(table.getByText('No scan requests match your filters.')).toBeVisible()
    await table.getByRole('button', { name: 'Clear filters' }).click()
    await expect(table.locator('tbody tr')).toHaveCount(8)
    const pages = page.getByRole('navigation', { name: 'Request pages' })
    await pages.getByRole('button', { name: 'Next' }).click()
    const cancel = table.getByRole('button', { name: 'Cancel request #101' })
    await expect(cancel).toBeVisible()
    await expect(pages.getByRole('button', { name: 'Next' })).toBeDisabled()
    await expect(table.getByRole('button', { name: 'View details for request #101' })).toBeEnabled()
    await cancel.scrollIntoViewIfNeeded()
    await page.screenshot({ path: info.outputPath('actions.png') })
    await cancel.click()
    const dialog = page.getByRole('dialog')
    await expect(dialog.getByRole('button', { name: 'Keep queued' })).toBeFocused()
    await page.keyboard.press('Escape')
    await expect(dialog).toBeHidden()
    expect(writes).toEqual([])
    await cancel.click()
    await dialog.getByRole('button', { name: 'Cancel request' }).click()
    await expect(table.getByText('Cancelled before starting')).toBeVisible()
    await expect(cancel).toHaveCount(0)
    expect(writes).toEqual(['/api/source-scan-queue/101/cancel'])
    await pages.getByRole('button', { name: 'Previous' }).click()
    await expect(table.locator('tbody tr')).toHaveCount(8)
    expect(errors).toEqual([])
  })
}

// An unavailable queue must remain distinguishable from a successful empty result.
test('Scan request loading, failure and retry', async ({ page }) => {
  await sourceOverview(page)
  let release
  const pending = new Promise((resolve) => {
    release = resolve
  })
  await page.route('**/api/source-scan-queue**', async (route) => {
    if (route.request().url().includes('/sources')) return route.fulfill({ json: [] })
    return route.fulfill({
      json: {
        items: [],
        total: 0,
        selected_source: null,
        as_of: '2026-11-21T13:00:00Z',
        day_started_at: '2026-11-21T00:00:00Z',
        summary: { running: 0, queued: 0, succeeded_today: 0, cancelled_today: 0 },
      },
    })
  })
  // Hold the initial request until the loading row is visible.
  await page.route(
    /\/api\/source-scan-queue(\?|$)/,
    async (route) => {
      await pending
      return route.fulfill({ status: 503, json: { detail: 'Unavailable' } })
    },
    { times: 1 },
  )
  await page.goto('/#admin/technical-metadata/scan-queue')
  await expect(page.getByText('Loading scan requests…')).toBeVisible()
  release()
  const alert = page.getByRole('alert').filter({ hasText: 'Unable to refresh the scan queue' })
  await expect(alert).toBeVisible()
  await alert.getByRole('button', { name: 'Retry' }).click()
  await expect(page.getByText(/No scan requests yet/)).toBeVisible()
  await expect(alert).toBeHidden()
})
