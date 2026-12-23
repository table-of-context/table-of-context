import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import MappingExcelDialog from './MappingExcelDialog.vue'
import { reviewMappings } from '../../services/logicalMappingExcel'

vi.mock('../../services/logicalMappingExcel', () => ({ reviewMappings: vi.fn() }))
const model = {
  id: 3,
  name: 'Claims',
  description: null,
  data_domain_id: 1,
  application_domain_id: null,
  data_domain_name: 'Finance',
  application_domain_name: null,
  can_set_data_domain: true,
  can_set_application_domain: false,
}

it('confirms only the exact workbook and selected model after a successful review', async () => {
  // A new selection cannot reuse approval for another model.
  const wrapper = mount(MappingExcelDialog, {
    props: { models: [model, { ...model, id: 4, name: 'Policy' }] },
  })
  const file = new File(['test'], 'links.xlsx')
  const input = wrapper.get('input')
  Object.defineProperty(input.element, 'files', { value: [file] })
  const button = () => wrapper.get('footer .tag-button--primary')
  expect(button().attributes('disabled')).toBeDefined()
  await wrapper.get('select').setValue('3')
  await input.trigger('change')
  const rows = [
    {
      sheet: 'Entities',
      row: 2,
      concept: 'Claim',
      current: 'old',
      target: 'new',
      result: 'Updated' as const,
      error: null,
    },
  ]
  vi.mocked(reviewMappings).mockResolvedValue({ token: 'proof', rows })
  await button().trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Before · old')
  expect(button().text()).toBe('Confirm import')
  await wrapper.get('select').setValue('4')
  expect(button().text()).toBe('Preview mappings')
  await button().trigger('click')
  await flushPromises()
  await button().trigger('click')
  await flushPromises()
  expect(reviewMappings).toHaveBeenLastCalledWith(4, file, 'proof')
  expect(wrapper.text()).toContain('Physical mappings saved')
  wrapper.unmount()
})
