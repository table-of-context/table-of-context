import { expect } from './browser.mjs'

// A standalone editor owns one breadcrumb and a single title above the form.
export async function expectEditorHero(page, family) {
  const hero = page.locator('.entity-hero--bleed')
  await expect(hero).toHaveAttribute('data-hero-family', family)
  await expect(hero.locator('.app-breadcrumb')).toHaveAttribute(
    'data-breadcrumb-placement',
    'integrated',
  )
  await expect(page.locator('h1')).toHaveCount(1)
  const title = hero.locator('h1')
  await expect(title).toHaveCSS('font-size', page.viewportSize().width <= 720 ? '24px' : '32px')
  await expect(title).toHaveCSS('font-weight', '700')
  const description = hero.locator('.page-header__description')
  await expect(description).toHaveCSS('font-size', '16px')
  const icon = hero.locator('.entity-hero-icon')
  await expect(icon).toHaveCSS('width', '64px')
  await expect(icon).toHaveCSS('height', '64px')

  // Compare rendered edges so a wrapped subtitle or badge cannot cover the form.
  const content = page.locator('.table-of-context-page-frame__content').first()
  const status = hero.locator('.page-header__status')
  const subtitle = await description.boundingBox()
  const heading = await title.boundingBox()
  expect(subtitle.y).toBeGreaterThanOrEqual(heading.y + heading.height - 1)
  expect((await icon.boundingBox()).x).toBeCloseTo(
    await content.evaluate(
      (el) => el.getBoundingClientRect().left + parseFloat(getComputedStyle(el).paddingLeft),
    ),
    0,
  )
  if (await status.count()) {
    await expect(status.locator('.table-of-context-status-badge')).toHaveCSS('font-size', '12px')
    const row = await status.boundingBox()
    expect(row.y - subtitle.y - subtitle.height).toBeCloseTo(12, 0)
    expect(row.y + row.height).toBeLessThanOrEqual((await content.boundingBox()).y)
  }
  expect(await hero.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true)
}
