import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import TableOfContextDetailFacts from './TableOfContextDetailFacts.vue'

it('keeps the vocabulary and source order of read-only facts in either layout', async () => {
  // A zero count and a negative decision are meaningful even without a publication date.
  const wrapper = mount(TableOfContextDetailFacts, {
    props: { columns: 2 },
    slots: {
      default: '<div><dt>Issues</dt><dd>0</dd></div><div><dt>Published</dt><dd>No</dd></div>',
    },
  })
  expect(wrapper.element.tagName).toBe('DL')
  expect(wrapper.attributes('data-columns')).toBe('2')
  await wrapper.setProps({ layout: 'rows', divided: true })
  expect(wrapper.attributes('data-columns')).toBeUndefined()
  expect(wrapper.classes()).toContain('detail-facts--divided')
  expect(wrapper.findAll('dt,dd').map((field) => field.text())).toEqual([
    'Issues',
    '0',
    'Published',
    'No',
  ])
})
