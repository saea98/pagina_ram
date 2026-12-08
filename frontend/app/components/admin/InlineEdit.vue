<script setup lang="ts">
const props = defineProps<{
  text: string
  label: string
  type?: string
  inputmode?: 'text' | 'decimal' | 'email' | 'numeric'
  locked?: boolean
}>()

const emit = defineEmits<{
  save: [value: string]
}>()

const open = ref(false)
const draft = ref('')
const field = ref<HTMLInputElement | null>(null)

async function begin() {
  if (props.locked) return
  draft.value = props.text
  open.value = true
  await nextTick()
  field.value?.focus()
  field.value?.select()
}

function commit() {
  if (!open.value) return
  const next = draft.value
  open.value = false
  if (next !== props.text) emit('save', next)
}

function cancel() {
  open.value = false
}
</script>

<template>
  <input
    v-if="open"
    ref="field"
    v-model="draft"
    class="inline-edit"
    :type="type ?? 'text'"
    :inputmode="inputmode ?? 'text'"
    :aria-label="label"
    :spellcheck="type === 'email' ? false : undefined"
    @blur="commit"
    @keydown.enter.prevent="($event.target as HTMLInputElement).blur()"
    @keydown.esc.prevent="cancel"
  />
  <span
    v-else
    class="inline-read"
    :class="{ 'is-locked': locked }"
    :title="locked ? undefined : `Doble clic para editar ${label}`"
    @dblclick="begin"
  >
    <slot>{{ text || '—' }}</slot>
  </span>
</template>
