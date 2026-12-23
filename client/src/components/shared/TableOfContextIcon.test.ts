import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TableOfContextIcon from './TableOfContextIcon.vue'

describe('TableOfContextIcon', () => {
  it('references a separate SVG file rather than an unsupported data URL', () => {
    const wrapper = mount(TableOfContextIcon, { props: { name: 'search' } })
    const href = wrapper.get('use').attributes('href')

    expect(href).not.toMatch(/^data:/)
    expect(href).toContain('table-of-context-icons.svg')
    expect(href).toMatch(/#search$/)
    expect(wrapper.get('svg').attributes('aria-hidden')).toBe('true')
  })

  it('updates the referenced symbol when the icon name changes', async () => {
    const wrapper = mount(TableOfContextIcon, { props: { name: 'chart' } })
    await wrapper.setProps({ name: 'shield' })
    expect(wrapper.get('use').attributes('href')).toMatch(/#shield$/)
  })
})
