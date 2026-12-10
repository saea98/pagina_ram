<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

type Status = 'pending' | 'in_progress' | 'waiting' | 'done' | 'cancelled'
type Priority = 'high' | 'medium' | 'low'
type Filter = 'open' | 'all' | 'overdue' | Status

interface AgendaItem {
  id: string
  artist_name: string
  title: string
  notes: string | null
  due_on: string | null
  priority: Priority
  status: Status
  overdue: boolean
}

interface AgendaList {
  items: AgendaItem[]
  artists: string[]
}

const statusLabels: Record<Status, string> = {
  pending: 'Pendiente',
  in_progress: 'En proceso',
  waiting: 'En espera',
  done: 'Hecho',
  cancelled: 'Cancelado',
}
const priorityLabels: Record<Priority, string> = {
  high: 'Alta',
  medium: 'Media',
  low: 'Baja',
}
const priorityOptions = (Object.keys(priorityLabels) as Priority[]).map((value) => ({
  value,
  label: priorityLabels[value],
}))
const filters: { id: Filter; label: string }[] = [
  { id: 'open', label: 'Abiertos' },
  { id: 'overdue', label: 'Vencidos' },
  { id: 'pending', label: 'Pendiente' },
  { id: 'in_progress', label: 'En proceso' },
  { id: 'waiting', label: 'En espera' },
  { id: 'done', label: 'Hechos' },
  { id: 'all', label: 'Todos' },
]

const toast = useState('admin-toast', () => '')
const filter = ref<Filter>('open')
const q = ref('')
const artist = ref('')
const report = ref<AgendaList | null>(null)
const loadError = ref('')
const creating = ref(false)
const saving = ref(false)
const openId = ref('')
const draft = reactive({
  artist_name: '',
  title: '',
  notes: '',
  due_on: '',
  priority: 'medium' as Priority,
  status: 'pending' as Status,
})

const openItem = computed(
  () => report.value?.items.find((item) => item.id === openId.value) ?? null,
)

function when(iso: string) {
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  }).format(new Date(`${iso}T00:00:00Z`))
}

async function load() {
  loadError.value = ''
  try {
    report.value = await adminFetch<AgendaList>('/admin/agenda', {
      query: {
        status: filter.value,
        q: q.value.trim() || undefined,
        artist: artist.value || undefined,
      },
    })
    if (openId.value && !report.value.items.some((item) => item.id === openId.value)) {
      openId.value = ''
    }
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

function showFilter(next: Filter) {
  filter.value = next
  void load()
}

function blankDraft() {
  draft.artist_name = artist.value
  draft.title = ''
  draft.notes = ''
  draft.due_on = ''
  draft.priority = 'medium'
  draft.status = 'pending'
}

function startCreate() {
  creating.value = true
  openId.value = ''
  blankDraft()
}

function edit(item: AgendaItem) {
  creating.value = false
  openId.value = openId.value === item.id ? '' : item.id
  draft.artist_name = item.artist_name
  draft.title = item.title
  draft.notes = item.notes ?? ''
  draft.due_on = item.due_on ?? ''
  draft.priority = item.priority
  draft.status = item.status
}

function payload() {
  return {
    artist_name: draft.artist_name.trim(),
    title: draft.title.trim(),
    notes: draft.notes.trim() || null,
    due_on: draft.due_on || null,
    priority: draft.priority,
    status: draft.status,
  }
}

async function createItem() {
  if (!draft.artist_name.trim() || !draft.title.trim()) {
    toast.value = 'Escribe el artista y el pendiente.'
    return
  }
  saving.value = true
  try {
    await adminFetch('/admin/agenda', { method: 'POST', body: payload() })
    creating.value = false
    blankDraft()
    toast.value = 'Pendiente anotado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function saveItem() {
  if (!openItem.value) return
  if (!draft.artist_name.trim() || !draft.title.trim()) {
    toast.value = 'Escribe el artista y el pendiente.'
    return
  }
  saving.value = true
  try {
    await adminFetch(`/admin/agenda/${openItem.value.id}`, { method: 'PATCH', body: payload() })
    toast.value = 'Pendiente actualizado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function saveCell(
  item: AgendaItem,
  field: 'artist_name' | 'title' | 'notes' | 'due_on' | 'priority',
  value: string,
) {
  const body: Record<string, string | null> = {}
  if (field === 'artist_name' || field === 'title') {
    if (!value.trim()) {
      toast.value = field === 'title' ? 'Escribe el pendiente.' : 'Escribe el artista.'
      return
    }
    body[field] = value.trim()
  } else if (field === 'notes') {
    body.notes = value.trim() || null
  } else if (field === 'due_on') {
    body.due_on = value || null
  } else if (value === 'high' || value === 'medium' || value === 'low') {
    body.priority = value
  } else {
    return
  }
  try {
    await adminFetch(`/admin/agenda/${item.id}`, { method: 'PATCH', body })
    toast.value = 'Dato actualizado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

async function setStatus(item: AgendaItem, status: Status) {
  try {
    await adminFetch(`/admin/agenda/${item.id}`, { method: 'PATCH', body: { status } })
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

function onStatus(item: AgendaItem, event: Event) {
  const value = (event.target as HTMLSelectElement).value
  if (
    value === 'pending' ||
    value === 'in_progress' ||
    value === 'waiting' ||
    value === 'done' ||
    value === 'cancelled'
  ) {
    void setStatus(item, value)
  }
}

async function toggleDone(item: AgendaItem) {
  await setStatus(item, item.status === 'done' ? 'pending' : 'done')
}

async function removeItem(item: AgendaItem) {
  if (!confirm(`¿Quitar el pendiente de ${item.artist_name}?`)) return
  saving.value = true
  try {
    await adminFetch(`/admin/agenda/${item.id}`, { method: 'DELETE' })
    if (openId.value === item.id) openId.value = ''
    toast.value = 'Pendiente quitado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

let searchTimer = 0
watch(q, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void load(), 250)
})
watch(artist, () => {
  void load()
})

await load()
</script>

<template>
  <div>
    <p class="finance-note">Pendientes de los artistas que llevamos.</p>

    <div class="erp-toolbar finance-toolbar">
      <input v-model="q" class="admin-search" type="search" placeholder="Buscar pendiente" />
      <label class="admin-field">
        <span class="sr-only">Artista</span>
        <select v-model="artist">
          <option value="">Todos los artistas</option>
          <option v-for="name in report?.artists ?? []" :key="name" :value="name">
            {{ name }}
          </option>
        </select>
      </label>
      <button class="erp-primary" type="button" @click="startCreate">Nuevo pendiente</button>
    </div>

    <div class="admin-tabs agenda-tabs" role="group" aria-label="Filtrar pendientes">
      <button
        v-for="item in filters"
        :key="item.id"
        class="admin-chip"
        type="button"
        :aria-pressed="filter === item.id"
        @click="showFilter(item.id)"
      >
        {{ item.label }}
      </button>
    </div>

    <form v-if="creating" class="finance-form" @submit.prevent="createItem">
      <label class="admin-field">
        <span>Artista</span>
        <input v-model="draft.artist_name" type="text" maxlength="160" list="agenda-artists" />
      </label>
      <label class="admin-field">
        <span>Pendiente</span>
        <input v-model="draft.title" type="text" maxlength="180" />
      </label>
      <label class="admin-field">
        <span>Fecha</span>
        <input v-model="draft.due_on" type="date" />
      </label>
      <label class="admin-field">
        <span>Prioridad</span>
        <select v-model="draft.priority">
          <option v-for="(label, key) in priorityLabels" :key="key" :value="key">
            {{ label }}
          </option>
        </select>
      </label>
      <label class="admin-field">
        <span>Nota</span>
        <input v-model="draft.notes" type="text" maxlength="2000" />
      </label>
      <button class="erp-primary" type="submit" :disabled="saving">Anotar</button>
    </form>

    <p class="finance-note">
      Doble clic en un dato para cambiarlo. Un clic en el pendiente abre el resto.
    </p>
    <p v-if="loadError" class="admin-error">{{ loadError }}</p>
    <p v-else-if="report && !report.items.length" class="admin-hint">
      No hay pendientes con ese filtro.
    </p>

    <div v-else-if="report" class="erp-table-wrap">
      <table class="erp-table">
        <thead>
          <tr>
            <th></th>
            <th>Artista</th>
            <th>Pendiente</th>
            <th>Fecha</th>
            <th>Prioridad</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="item in report.items"
            :key="item.id"
            :class="{ 'is-open': openId === item.id }"
          >
            <td>
              <input
                class="agenda-check"
                type="checkbox"
                :checked="item.status === 'done'"
                :aria-label="`Marcar ${item.title}`"
                @change="toggleDone(item)"
              />
            </td>
            <td>
              <AdminInlineEdit
                :text="item.artist_name"
                label="artista"
                list="agenda-artists"
                @save="saveCell(item, 'artist_name', $event)"
              />
            </td>
            <td>
              <AdminInlineEdit
                :text="item.title"
                label="pendiente"
                @pick="edit(item)"
                @save="saveCell(item, 'title', $event)"
              >
                <span
                  class="erp-name"
                  :class="{ 'agenda-title': true, 'is-done': item.status === 'done' }"
                >
                  {{ item.title }}
                </span>
              </AdminInlineEdit>
              <AdminInlineEdit
                :text="item.notes ?? ''"
                label="nota"
                @save="saveCell(item, 'notes', $event)"
              >
                <div class="erp-muted">{{ item.notes || '—' }}</div>
              </AdminInlineEdit>
            </td>
            <td :class="{ 'is-loss': item.overdue }">
              <AdminInlineEdit
                :text="item.due_on ?? ''"
                label="fecha"
                type="date"
                @save="saveCell(item, 'due_on', $event)"
              >
                {{ item.due_on ? when(item.due_on) : 'Sin fecha' }}
              </AdminInlineEdit>
              <span v-if="item.overdue"> · Vencido</span>
            </td>
            <td>
              <AdminInlineEdit
                :text="item.priority"
                label="prioridad"
                :options="priorityOptions"
                @save="saveCell(item, 'priority', $event)"
              >
                <span class="erp-status" :data-status="item.priority">
                  {{ priorityLabels[item.priority] }}
                </span>
              </AdminInlineEdit>
            </td>
            <td>
              <select class="agenda-status" :value="item.status" @change="onStatus(item, $event)">
                <option v-for="(label, key) in statusLabels" :key="key" :value="key">
                  {{ label }}
                </option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <form v-if="openItem" class="finance-person" @submit.prevent="saveItem">
      <h2>{{ openItem.artist_name }}</h2>
      <div class="finance-entry">
        <label class="admin-field">
          <span>Artista</span>
          <input v-model="draft.artist_name" type="text" maxlength="160" list="agenda-artists" />
        </label>
        <label class="admin-field">
          <span>Pendiente</span>
          <input v-model="draft.title" type="text" maxlength="180" />
        </label>
        <label class="admin-field">
          <span>Fecha</span>
          <input v-model="draft.due_on" type="date" />
        </label>
        <label class="admin-field">
          <span>Prioridad</span>
          <select v-model="draft.priority">
            <option v-for="(label, key) in priorityLabels" :key="key" :value="key">
              {{ label }}
            </option>
          </select>
        </label>
        <label class="admin-field">
          <span>Estado</span>
          <select v-model="draft.status">
            <option v-for="(label, key) in statusLabels" :key="key" :value="key">
              {{ label }}
            </option>
          </select>
        </label>
        <label class="admin-field">
          <span>Nota</span>
          <input v-model="draft.notes" type="text" maxlength="2000" />
        </label>
      </div>
      <div class="finance-actions">
        <button class="erp-primary" type="submit" :disabled="saving">Guardar</button>
        <button
          class="erp-icon erp-danger"
          type="button"
          :disabled="saving"
          @click="removeItem(openItem)"
        >
          Quitar
        </button>
      </div>
    </form>

    <datalist id="agenda-artists">
      <option v-for="name in report?.artists ?? []" :key="name" :value="name" />
    </datalist>
  </div>
</template>
