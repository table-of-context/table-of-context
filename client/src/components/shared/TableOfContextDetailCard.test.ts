import { mount } from '@vue/test-utils'
import { h } from 'vue'
import { expect, it, vi } from 'vitest'
import TableOfContextDetailCard from './TableOfContextDetailCard.vue'

it('labels repeated sections independently and omits unused card areas', () => {
  // A page may include several records with the same title.
  const page = mount({
    render: () => [1, 2].map(() => h(TableOfContextDetailCard, { title: 'Definition' })),
  })
  const titles = page.findAll('h2')
  expect(titles).toHaveLength(2)
  expect(titles[0].attributes('id')).not.toBe(titles[1].attributes('id'))
  for (const title of titles) {
    expect(title.text()).toBe('Definition')
    const card = title.element.closest('section')
    expect(card?.getAttribute('aria-labelledby')).toBe(title.attributes('id'))
    expect(card?.children).toHaveLength(1)
    expect(card?.querySelector('span')).toBeNull()
  }
})

it('preserves the caller’s heading level, anchor and navigation semantics', () => {
  // A nested Related links card is a labelled navigation landmark.
  const card = mount(TableOfContextDetailCard, {
    props: { as: 'nav', headingLevel: 3, title: 'Related links', titleId: 'related' },
    slots: { default: '<a href="#products">Browse products</a>' },
  })
  expect(card.get('nav').attributes('aria-labelledby')).toBe('related')
  expect(card.get('h3#related').text()).toBe('Related links')
  expect(card.get('a').attributes('href')).toBe('#products')
})

it('keeps status and controls separate from the accessible heading and delegates actions', async () => {
  // The feature owns permissions and actions while the frame preserves reading order.
  const edit = vi.fn()
  const card = mount(TableOfContextDetailCard, {
    props: { title: 'Ownership', as: 'article' },
    slots: {
      icon: '<svg />',
      badge: '<span>Draft</span>',
      description: 'Responsible team',
      actions: () => h('button', { onClick: edit }, 'Edit'),
      default: '<p>Finance</p>',
      footer: '<a href="#domains">View domains</a>',
    },
  })
  expect(card.get('h2').text()).toBe('Ownership')
  expect(card.get('svg').element.closest('[aria-hidden="true"]')).not.toBeNull()
  expect(card.get('article').text()).toBe('OwnershipDraftResponsible teamEditFinanceView domains')
  await card.get('button').trigger('click')
  expect(edit).toHaveBeenCalledOnce()
})

it('uses a native summary for a disclosure with a nested group on the same surface', () => {
  // A collapsed term panel exposes one summary and keeps its nested title in the body.
  const card = mount(TableOfContextDetailCard, {
    props: { as: 'details', title: 'Relationships' },
    slots: {
      default: () =>
        h(TableOfContextDetailCard, {
          embedded: true,
          headingLevel: 3,
          title: 'Incoming relationships',
        }),
    },
  })
  expect(card.get('details').element.open).toBe(false)
  expect(card.get('details > summary h2').text()).toBe('Relationships')
  expect(card.get('.detail-card__body > .detail-card--embedded h3').text()).toBe(
    'Incoming relationships',
  )
})

it('keeps linked product names inside the labelled heading', () => {
  // A product in a saved contract must still open its catalogue record.
  const card = mount(TableOfContextDetailCard, {
    props: { title: 'Customer profile', titleId: 'product' },
    slots: { title: '<a href="#products/22">Customer profile</a>' },
  })
  expect(card.get('h2#product a').attributes('href')).toBe('#products/22')
  expect(card.attributes('aria-labelledby')).toBe('product')
})
