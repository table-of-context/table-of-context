import { DOMWrapper, mount } from '@vue/test-utils'
import { afterEach, expect, it } from 'vitest'
import TableOfContextConfirmationDialog from './TableOfContextConfirmationDialog.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

it.each([false, true])(
  'preserves default decisions with optional workflow actions set to %s',
  async (actions) => {
    // Extra workflow checks belong before confirmation while ordinary dialogs keep their original buttons.
    const wrapper = mount(TableOfContextConfirmationDialog, {
      attachTo: document.body,
      props: {
        open: true,
        title: 'Move assets',
        message: 'Review the move.',
        confirmLabel: 'Move assets',
      },
      slots: actions ? { actions: '<button type="button">Validate</button>' } : {},
      global: { stubs: { teleport: true } },
    })
    expect(wrapper.findAll('button').map((button) => button.text())).toEqual(
      actions ? ['Cancel', 'Validate', 'Move assets'] : ['Cancel', 'Move assets'],
    )
    if (actions) {
      await wrapper.findAll('button')[1].trigger('click')
      expect(wrapper.emitted('decide')).toBeUndefined()
    }
    await wrapper.findAll('button')[0].trigger('click')
    expect(wrapper.emitted('decide')).toEqual([[false]])
    wrapper.unmount()
  },
)

it('keeps a failed deletion open for retry and protects an in-flight decision', async () => {
  // Closing a warning must never imply that the server accepted a deletion.
  const wrapper = mount(TableOfContextConfirmationDialog, {
    attachTo: document.body,
    props: {
      open: false,
      title: 'Delete domain?',
      message: 'This cannot be undone.',
      confirmLabel: 'Delete domain',
      deferClose: true,
      danger: true,
    },
  })
  const original = document.body.style.overflow
  await wrapper.setProps({ open: true })
  const dialog = new DOMWrapper(document.body).get('dialog')
  const cancel = dialog.get('.button-secondary')
  expect(document.activeElement).toBe(cancel.element)
  await dialog.get('.button-primary').trigger('click')
  expect(dialog.element.open).toBe(true)
  await wrapper.setProps({ busy: true })
  await dialog.trigger('cancel')
  expect(wrapper.emitted('decide')).toEqual([[true]])
  expect(dialog.findAll('button:disabled')).toHaveLength(2)
  expect(document.body.style.overflow).toBe('hidden')
  await wrapper.setProps({ busy: false, error: 'The domain changed.' })
  expect(dialog.get('[role="alert"]').text()).toBe('The domain changed.')
  expect(document.activeElement).toBe(cancel.element)
  await dialog.trigger('cancel')
  expect(wrapper.emitted('decide')).toEqual([[true], [false]])
  await wrapper.setProps({ open: false })
  expect(document.body.style.overflow).toBe(original)
  wrapper.unmount()
})
