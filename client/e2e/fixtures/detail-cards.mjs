import { expect } from './browser.mjs'

// Check the visible content edges, including any spacing added by the page hosting the card.
export async function expectDetailCards(
  cards,
  minimum,
  context,
  { facts = false, reading = false } = {},
) {
  // Resolve the workspace theme independently of any local heading overrides.
  const reference = await cards.first().evaluate((card) => {
    const sample = document.createElement('span')
    sample.style.cssText = 'position:fixed;color:var(--fg-heading);font-family:var(--font-family)'
    card.parentElement.append(sample)
    const { color, fontFamily } = getComputedStyle(sample)
    sample.remove()
    return { color, fontFamily }
  })
  // Measure the frame independently of title wrapping, icons and taller header controls.
  const sizes = await cards.evaluateAll((elements) =>
    elements.map((card) => {
      const frame = card.getBoundingClientRect()
      const header = card.querySelector('.detail-card__header').getBoundingClientRect()
      const title = getComputedStyle(card.querySelector('.detail-card__title'))
      const content = card.querySelector('.detail-card__body')
      const body = content.getBoundingClientRect()
      const children = [...content.children]
        .map((element) => element.getBoundingClientRect())
        .filter((rect) => rect.height)
      const first = children[0]
      const last = card.lastElementChild.getBoundingClientRect()
      return [
        header.top - frame.top - card.clientTop,
        header.left - frame.left - card.clientLeft,
        body.left - frame.left - card.clientLeft,
        frame.right - body.right - card.clientLeft,
        first.top - header.bottom,
        first.left - body.left,
        body.bottom - children.at(-1).bottom,
        frame.bottom - last.bottom - card.clientTop,
        title.fontSize,
        title.fontWeight,
        title.lineHeight,
        title.fontFamily,
        title.color,
        getComputedStyle(card).borderRadius,
      ]
    }),
  )
  expect(sizes.length).toBeGreaterThanOrEqual(minimum)
  for (const [index, size] of sizes.entries())
    expect(size, context + ' card ' + index).toEqual([
      16,
      16,
      16,
      16,
      12,
      0,
      0,
      16,
      '19px',
      '600',
      '25.65px',
      reference.fontFamily,
      reference.color,
      '12px',
    ])
  if (reading) await expectCardReading(cards, context)
  if (facts) await expectDetailFacts(cards.locator('dl.detail-facts:visible'), context)
}

// Opt in only on cards that present labelled facts. Tables and editorial content have separate roles.
export async function expectDetailFacts(lists, context) {
  const groups = await lists.evaluateAll((elements) =>
    elements.map((list) => {
      const rect = list.getBoundingClientRect()
      const pairs = [...list.children]
      const typography = (selector) =>
        [...list.querySelectorAll(selector)].map((node) => {
          const style = getComputedStyle(node)
          return [style.fontSize, style.fontWeight, style.lineHeight]
        })
      return {
        count: pairs.length,
        edges: [
          pairs[0].getBoundingClientRect().top - rect.top,
          rect.bottom - Math.max(...pairs.map((pair) => pair.getBoundingClientRect().bottom)),
        ],
        overflow: list.scrollWidth - list.clientWidth,
        labels: typography(':scope > div > dt'),
        values: typography(':scope > div > dd:not(.detail-facts__prose)'),
        captions: typography('time,small'),
        prose: typography('.detail-facts__prose'),
      }
    }),
  )
  expect(groups.length, context).toBeGreaterThan(0)
  for (const group of groups) {
    expect(group.count, context).toBeGreaterThan(0)
    expect(group.edges, context).toEqual([0, 0])
    expect(group.overflow, context).toBeLessThanOrEqual(0)
    expect(group.labels, context).toHaveLength(group.count)
    expect(group.values.length + group.prose.length, context).toBe(group.count)
    for (const label of group.labels) expect(label, context).toEqual(['14px', '600', '21px'])
    for (const value of group.values) expect(value, context).toEqual(['14px', '400', '21px'])
    for (const caption of group.captions)
      expect(caption, context).toEqual(['13px', '400', '19.5px'])
    for (const prose of group.prose) expect(prose, context).toEqual(['16px', '400', '24px'])
  }
}

// Check the text roles on rendered cards, where page-specific selectors can change inherited styles.
export async function expectCardReading(cards, context) {
  const elements = await cards
    .locator(
      '.detail-card__prose:visible, .detail-card__list:visible, .detail-card__item-title:visible, .detail-card__excerpt:visible, .detail-card__link:visible',
    )
    .evaluateAll((nodes) =>
      nodes.map((node) => {
        const style = getComputedStyle(node)
        return {
          role: [...node.classList].find((name) => name.startsWith('detail-card__')),
          type: [style.fontSize, style.fontWeight, style.lineHeight],
          gap: style.rowGap,
          overflow: node.scrollWidth - node.clientWidth,
        }
      }),
    )
  const roles = {
    'detail-card__prose': ['16px', '400', '24px'],
    'detail-card__list': ['14px', '400', '21px'],
    'detail-card__item-title': ['14px', '600', '21px'],
    'detail-card__excerpt': ['13px', '400', '19.5px'],
    'detail-card__link': ['14px', '600', '21px'],
  }
  expect(elements.length, context).toBeGreaterThan(0)
  for (const item of elements) {
    expect(item.type, context + ' ' + item.role).toEqual(roles[item.role])
    expect(item.overflow, context + ' ' + item.role).toBeLessThanOrEqual(0)
    if (item.role === 'detail-card__list') expect(item.gap, context).toBe('8px')
  }
}
