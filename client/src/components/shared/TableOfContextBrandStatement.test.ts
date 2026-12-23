import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TableOfContextBrandStatement from './TableOfContextBrandStatement.vue'

describe('TableOfContextBrandStatement', () => {
  it('shows its default brand message on one line', () => {
    const wrapper = mount(TableOfContextBrandStatement)

    expect(wrapper.get('.table-of-context-brand-statement').text()).toBe('Discover trusted data')
  })
})
