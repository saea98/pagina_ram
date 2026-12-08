<script setup lang="ts">
const props = defineProps<{
  text: string
  label: string
  type?: string
  inputmode?: 'text' | 'decimal' | 'email' | 'numeric'
  list?: string
  options?: { value: string; label: string }[]
  locked?: boolean
}>()

const emit = defineEmits<{
  save: [value: string]
  pick: []
}>()

const open = ref(false)
const draft = ref('')
const field = ref<HTMLInputElement | HTMLSelectElement | null>(null)
let arm: ReturnType<typeof setTimeout> | undefined

function onClick() {
  if (props.locked || open.value) return
  clearTimeout(arm)
  arm = setTimeout(() => emit('pick'), 280)
}

async function begin() {
  clearTimeout(arm)
  if (props.locked) return
  draft.value = props.text
  open.value = true
  await nextTick()
  field.value?.focus()
  if (field.value instanceof HTMLInputElement) field.value.select()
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
  <select
    v-if="open && options"
    ref="field"
    v-model="draft"
    class="inline-edit"
    :aria-label="label"
    @change="commit"
    @blur="commit"
    @keydown.esc.prevent="cancel"
  >
    <option v-for="option in options" :key="option.value" :value="option.value">
      {{ option.label }}
    </option>
  </select>
  <input
    v-else-if="open"
    ref="field"
    v-model="draft"
    class="inline-edit"
    :type="type ?? 'text'"
    :inputmode="inputmode ?? 'text'"
    :list="list"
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
    @click="onClick"
    @dblclick="begin"
  >
    <slot>{{ text || '—' }}</slot>
  </span>
</template>
