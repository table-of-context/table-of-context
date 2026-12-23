import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import SourceTableOfContextCatalogs from './SourceTableOfContextCatalogs.vue'
import {
  getTableOfContextCatalogOptions,
  getTableOfContextCatalogSettings,
  saveTableOfContextCatalogSettings,
} from '../../services/sourceTableOfContextCatalogs'
vi.mock('../../services/sourceTableOfContextCatalogs', () => ({
  getTableOfContextCatalogOptions: vi.fn(),
  getTableOfContextCatalogSettings: vi.fn(),
  saveTableOfContextCatalogSettings: vi.fn(),
}))
// Saved hidden rows remain part of the revision-guarded payload and never disappear through display filtering.
const settings = {
  revision: 'revision-1',
  domains: [
    { domain_id: 1, domain_name: 'Customer', within_domain: null, cross_domain: null },
    {
      domain_id: 2,
      domain_name: 'Finance',
      within_domain: 'existing_destination',
      cross_domain: null,
    },
  ],
}
beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(getTableOfContextCatalogSettings).mockResolvedValue(structuredClone(settings))
  vi.mocked(getTableOfContextCatalogOptions).mockResolvedValue({
    catalogs: ['customer_prod', 'existing_destination'],
    eligible_domain_ids: [1],
    catalogs_by_domain: { 1: ['customer_prod'] },
  })
  vi.mocked(saveTableOfContextCatalogSettings).mockResolvedValue(structuredClone(settings))
})
it('shows only domains with mapped catalogs and preserves hidden assignments when saving', async () => {
  const view = mount(SourceTableOfContextCatalogs, {
    props: { sourceId: 2 },
    global: {
      stubs: {
        TableOfContextCatalogPicker: {
          props: ['modelValue', 'label'],
          emits: ['update:modelValue'],
          template:
            '<button :aria-label="label" @click="$emit(\'update:modelValue\',\'customer_prod\')">Choose</button>',
        },
      },
    },
  })
  await flushPromises()
  expect(view.find('tbody').text()).toContain('Customer')
  expect(view.find('tbody').text()).not.toContain('Finance')
  expect(view.text()).toContain('2 catalog assignments pending')
  await view.get('[aria-label="Customer within-domain catalog"]').trigger('click')
  await view
    .findAll('button')
    .find((button) => button.text() === 'Save assignments')!
    .trigger('click')
  await flushPromises()
  expect(saveTableOfContextCatalogSettings).toHaveBeenCalledWith(2, {
    revision: 'revision-1',
    domains: [{ ...settings.domains[0], within_domain: 'customer_prod' }, settings.domains[1]],
  })
  view.unmount()
})
it('refreshes visibility when published mappings change and explains an empty mapping', async () => {
  const view = mount(SourceTableOfContextCatalogs, { props: { sourceId: 2 } })
  await flushPromises()
  vi.mocked(getTableOfContextCatalogOptions).mockResolvedValue({
    catalogs: ['customer_prod'],
    eligible_domain_ids: [],
    catalogs_by_domain: {},
  })
  await view
    .findAll('button')
    .find((button) => button.text() === 'Refresh catalogs')!
    .trigger('click')
  await flushPromises()
  expect(view.findAll('tbody tr')).toHaveLength(0)
  expect(view.text()).toContain('No Data Domains have catalogs assigned by the published mappings.')
  expect(view.text()).toContain('0 Data Domains')
  view.unmount()
})

it('limits both catalog pickers to their own published domain mapping', async () => {
  // Live catalogs for other domains must never become deployable choices in this row.
  const view = mount(SourceTableOfContextCatalogs, { props: { sourceId: 2 } })
  await flushPromises()
  for (const picker of view.findAllComponents({ name: 'TableOfContextCatalogPicker' })) {
    expect(picker.props('catalogs')).toEqual(['customer_prod'])
  }
  view.unmount()
})

it('explains approved secure view deployment before the catalog destinations', async () => {
  // Administrators see the purpose and approval boundary before choosing destinations.
  const view = mount(SourceTableOfContextCatalogs, { props: { sourceId: 2 } })
  await flushPromises()
  expect(view.get('aside').text()).toContain('Secure access for approved Use Case Activities')
  expect(view.get('aside').text()).toContain('column access, masking and row filters')
  expect(view.findAll('ol li')).toHaveLength(3)
  expect(view.get('.table-of-context-catalogs__destinations h3.detail-card__title').text()).toBe(
    'Catalog destinations',
  )
  view.unmount()
})

it('shows the shared fetching dialog until catalog loading settles', async () => {
  // Entering Table of Context catalogs and explicitly refreshing both use the same automatic loading feedback.
  let resolve!: (value: Awaited<ReturnType<typeof getTableOfContextCatalogOptions>>) => void
  vi.mocked(getTableOfContextCatalogOptions).mockImplementationOnce(
    () =>
      new Promise((done) => {
        resolve = done
      }),
  )
  const view = mount(SourceTableOfContextCatalogs, { props: { sourceId: 2 } })
  await flushPromises()
  expect(view.findComponent({ name: 'UnityCatalogFetchDialog' }).props('state')).toBe('loading')
  resolve({
    catalogs: ['customer_prod'],
    eligible_domain_ids: [1],
    catalogs_by_domain: { 1: ['customer_prod'] },
  })
  await flushPromises()
  expect(view.findComponent({ name: 'UnityCatalogFetchDialog' }).exists()).toBe(false)
  let reject!: (reason: Error) => void
  vi.mocked(getTableOfContextCatalogOptions).mockImplementationOnce(
    () =>
      new Promise((_done, fail) => {
        reject = fail
      }),
  )
  await view
    .findAll('button')
    .find((button) => button.text() === 'Refresh catalogs')!
    .trigger('click')
  expect(view.findComponent({ name: 'UnityCatalogFetchDialog' }).exists()).toBe(true)
  reject(new Error('Unable to fetch catalogs'))
  await flushPromises()
  expect(view.findComponent({ name: 'UnityCatalogFetchDialog' }).exists()).toBe(false)
  expect(view.get('[role="alert"]').text()).toContain(
    'Catalogs could not be fetched from Unity Catalog',
  )
  expect(view.find('.table-of-context-catalogs__destinations').exists()).toBe(false)
  // Retrying restores the existing assignments card after the connection recovers.
  await view.get('[role="alert"] button').trigger('click')
  await flushPromises()
  expect(view.find('[role="alert"]').exists()).toBe(false)
  expect(view.find('.table-of-context-catalogs__destinations').exists()).toBe(true)
  view.unmount()
})

it('shows one actionable Unity Catalog notice when the connection is missing', async () => {
  // Both initial reads may fail for one missing connection; present a single business-facing explanation.
  vi.mocked(getTableOfContextCatalogOptions).mockRejectedValueOnce(
    new Error('Source system connection not found'),
  )
  vi.mocked(getTableOfContextCatalogSettings).mockRejectedValueOnce(
    new Error('Source system connection not found'),
  )
  const view = mount(SourceTableOfContextCatalogs, { props: { sourceId: 3 } })
  await flushPromises()
  expect(view.find('.table-of-context-catalogs__destinations').exists()).toBe(false)
  expect(view.findAll('[role="alert"]')).toHaveLength(1)
  expect(view.get('[role="alert"]').classes()).toContain('table-of-context-catalogs__notice')
  expect(view.get('[role="alert"]').text()).toContain(
    'Check the source system configuration and try again.',
  )
  expect(view.text()).not.toContain('Source system connection not found')
  expect(view.find('table').exists()).toBe(false)
  await view.get('[role="alert"] button').trigger('click')
  await flushPromises()
  expect(view.find('[role="alert"]').exists()).toBe(false)
  expect(view.find('.table-of-context-catalogs__destinations').exists()).toBe(true)
  view.unmount()
})
