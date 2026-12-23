import { onMounted, watch } from 'vue'

let openDialogs = 0
let previousOverflow = ''

export function useDialogScrollLock(isOpen: () => boolean = () => true) {
  // Confirmations can stay mounted between decisions. Count only visible dialogs.
  onMounted(() => {
    watch(
      isOpen,
      (open, _, onCleanup) => {
        if (!open) return
        if (openDialogs === 0) {
          previousOverflow = document.body.style.overflow
          document.body.style.overflow = 'hidden'
        }
        openDialogs++
        // A nested editor releases only its own lock on close or navigation.
        onCleanup(() => {
          openDialogs--
          if (openDialogs === 0) document.body.style.overflow = previousOverflow
        })
      },
      { immediate: true },
    )
  })
}
