<script setup lang="ts">
import type { AdminSection } from '~/admin/fields'
import { adminErrorMessage } from '~/composables/useAdminApi'
import { useResource, type ResourceRow } from '~/composables/useResource'

const props = defineProps<{ section: AdminSection; sectionKey: string }>()
const toast = defineModel<string>('toast', { default: '' })
const api = useResource<ResourceRow>(props.section.api)
const query = ref('')
const rows = ref<ResourceRow[]>([])
const error = ref('')
const page = ref(1)
const pageSize = ref(10)
const pageCount = computed(() => Math.max(1, Math.ceil(rows.value.length / pageSize.value)))
const visibleRows = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return rows.value.slice(start, start + pageSize.value).map((row, index) => ({
    row,
    index: start + index,
  }))
})

async function load() {
  const result = await api.list(query.value)
  rows.value = result.items
}

await load()

let searchTimer = 0
watch(query, () => {
  page.value = 1
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void load(), 250)
})

watch(rows, () => {
  if (page.value > pageCount.value) page.value = pageCount.value
})

async function persistOrder() {
  await api.reorder(rows.value.map((row) => row.id))
  toast.value = 'Orden guardado'
}

async function move(index: number, direction: -1 | 1) {
  const next = index + direction
  if (next < 0 || next >= rows.value.length) return
  const copy = rows.value.slice()
  const [item] = copy.splice(index, 1)
  if (!item) return
  copy.splice(next, 0, item)
  rows.value = copy
  await persistOrder()
}

async function toggle(row: ResourceRow) {
  await api.update(row.id, { is_published: !row.is_published })
  row.is_published = !row.is_published
  toast.value = row.is_published ? 'Publicado' : 'Oculto'
}

async function remove(row: ResourceRow) {
  if (
    !confirm(
      `¿Eliminar “${props.section.label(row)}”? Deja de mostrarse en el sitio. Esta acción no se deshace desde el panel.`,
    )
  )
    return
  try {
    await api.remove(row.id)
    rows.value = rows.value.filter((item) => item.id !== row.id)
    toast.value = 'Eliminado'
  } catch (reason) {
    error.value = adminErrorMessage(reason)
  }
}
</script>

<template>
  <div class="erp-toolbar">
    <input
      v-model="query"
      class="admin-search"
      type="search"
      :placeholder="`Buscar ${section.singular}`"
      @search="load"
    />
    <NuxtLink class="erp-primary" :to="`/admin/${sectionKey}/nuevo`">
      Agregar {{ section.singular }}
    </NuxtLink>
  </div>
  <p v-if="!rows.length" class="admin-empty">
    {{ query ? 'Nada coincide con esa búsqueda.' : section.empty }}
  </p>
  <div v-else class="erp-table-wrap">
    <table class="erp-table">
      <thead>
        <tr>
          <th>Nombre</th>
          <th>Detalle</th>
          <th>Estado</th>
          <th>Orden</th>
          <th><span class="sr-only">Acciones</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="{ row, index } in visibleRows" :key="row.id">
          <td>
            <NuxtLink class="erp-name" :to="`/admin/${sectionKey}/${row.id}`">
              {{ section.label(row) }}
            </NuxtLink>
          </td>
          <td class="erp-muted">{{ section.meta(row) }}</td>
          <td>
            <button
              class="erp-status"
              type="button"
              :data-status="row.is_published ? 'published' : 'hidden'"
              @click="toggle(row)"
            >
              {{ row.is_published ? 'Publicado' : 'Oculto' }}
            </button>
          </td>
          <td>
            <div class="erp-order">
              <button class="erp-icon" type="button" aria-label="Subir" @click="move(index, -1)">
                ↑
              </button>
              <button class="erp-icon" type="button" aria-label="Bajar" @click="move(index, 1)">
                ↓
              </button>
            </div>
          </td>
          <td>
            <button class="erp-icon erp-danger" type="button" @click="remove(row)">Eliminar</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <footer v-if="rows.length" class="erp-pager">
    <label>
      Mostrar
      <select v-model.number="pageSize" @change="page = 1">
        <option :value="10">10</option>
        <option :value="20">20</option>
        <option :value="50">50</option>
      </select>
    </label>
    <div class="erp-pages">
      <button class="erp-icon" type="button" :disabled="page <= 1" @click="page -= 1">
        Anterior
      </button>
      <span>{{ page }} / {{ pageCount }}</span>
      <button class="erp-icon" type="button" :disabled="page >= pageCount" @click="page += 1">
        Siguiente
      </button>
    </div>
  </footer>
  <p v-if="error" class="admin-error">{{ error }}</p>
</template>
