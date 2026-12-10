<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

interface ServiceItem {
  id: string
  category: string
  name: string
  duration: string | null
  notes: string | null
  price_n1_cents: number | null
  price_n2_cents: number | null
  price_n3_cents: number | null
  sort_order: number
}

interface Adjustment {
  id: string
  percent_hundredths: number
  note: string | null
  created_at: string
}

interface Catalog {
  items: ServiceItem[]
  adjustments: Adjustment[]
}

const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const toast = useState('admin-toast', () => '')
const catalog = ref<Catalog | null>(null)
const loadError = ref('')
const formError = ref('')
const inflationError = ref('')
const saving = ref(false)
const inflating = ref(false)
const simulating = ref(false)
const dialogOpen = ref(false)
const editingId = ref('')
const firstField = ref<HTMLInputElement | null>(null)
const selected = ref<string[]>([])
const inflation = reactive({ percent: '', note: '' })
const form = reactive({
  category: '',
  name: '',
  duration: '',
  notes: '',
  n1: '',
  n2: '',
  n3: '',
})

const editing = computed(
  () => catalog.value?.items.find((item) => item.id === editingId.value) ?? null,
)
const inflationHundredths = computed(() => {
  const percent = Number(inflation.percent.trim().replace(',', '.'))
  if (!Number.isFinite(percent) || percent <= 0 || percent > 100) return null
  return Math.round(percent * 100)
})

function inflateCents(cents: number, hundredths: number) {
  const grown = Math.round((cents * (10_000 + hundredths)) / 10_000)
  return Math.round(grown / 100) * 100
}

function nextPrice(cents: number | null) {
  const hundredths = inflationHundredths.value
  if (cents == null || hundredths == null) return null
  const next = inflateCents(cents, hundredths)
  return next === cents ? null : next
}

function rowChanges(item: ServiceItem) {
  return (
    nextPrice(item.price_n1_cents) != null ||
    nextPrice(item.price_n2_cents) != null ||
    nextPrice(item.price_n3_cents) != null
  )
}

const changedCount = computed(() => {
  if (!simulating.value) return 0
  return (catalog.value?.items ?? []).filter(
    (item) => selected.value.includes(item.id) && rowChanges(item),
  ).length
})

const groups = computed(() => {
  const order: string[] = []
  const map = new Map<string, ServiceItem[]>()
  for (const item of catalog.value?.items ?? []) {
    if (!map.has(item.category)) {
      map.set(item.category, [])
      order.push(item.category)
    }
    map.get(item.category)?.push(item)
  }
  return order.map((category) => ({ category, items: map.get(category) ?? [] }))
})

function money(cents: number | null) {
  if (cents == null) return '—'
  return pesos.format(cents / 100)
}

function pesosInput(cents: number | null) {
  if (cents == null) return ''
  return String(cents / 100)
}

function toCents(value: string) {
  const text = value.trim().replace(',', '.')
  if (!text) return null
  const amount = Number(text)
  if (!Number.isFinite(amount) || amount < 0) return undefined
  return Math.round(amount * 100)
}

async function load() {
  loadError.value = ''
  try {
    catalog.value = await adminFetch<Catalog>('/admin/catalog')
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

function fillForm(item: ServiceItem | null) {
  editingId.value = item?.id ?? ''
  form.category = item?.category ?? ''
  form.name = item?.name ?? ''
  form.duration = item?.duration ?? ''
  form.notes = item?.notes ?? ''
  form.n1 = pesosInput(item?.price_n1_cents ?? null)
  form.n2 = pesosInput(item?.price_n2_cents ?? null)
  form.n3 = pesosInput(item?.price_n3_cents ?? null)
  formError.value = ''
}

async function openDialog(item: ServiceItem | null) {
  fillForm(item)
  dialogOpen.value = true
  await nextTick()
  firstField.value?.focus()
}

function dismissDialog() {
  dialogOpen.value = false
  fillForm(null)
}

function closeDialog() {
  if (saving.value) return
  dismissDialog()
}

function prices() {
  const n1 = toCents(form.n1)
  const n2 = toCents(form.n2)
  const n3 = toCents(form.n3)
  if (n1 === undefined || n2 === undefined || n3 === undefined) return null
  return {
    price_n1_cents: n1,
    price_n2_cents: n2,
    price_n3_cents: n3,
  }
}

async function save() {
  const amount = prices()
  if (!form.category.trim() || !form.name.trim() || !amount) {
    formError.value = 'Revisa el nombre y que los precios sean números.'
    return
  }
  saving.value = true
  formError.value = ''
  const body = {
    category: form.category.trim(),
    name: form.name.trim(),
    duration: form.duration.trim() || null,
    notes: form.notes.trim() || null,
    ...amount,
  }
  try {
    if (editing.value) {
      await adminFetch(`/admin/catalog/${editing.value.id}`, { method: 'PATCH', body })
      toast.value = 'Servicio actualizado.'
    } else {
      await adminFetch('/admin/catalog', { method: 'POST', body })
      toast.value = 'Servicio agregado.'
    }
    dismissDialog()
    await load()
  } catch (error) {
    formError.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function saveCell(
  item: ServiceItem,
  field: 'name' | 'duration' | 'notes' | 'n1' | 'n2' | 'n3',
  value: string,
) {
  const body: Record<string, string | number | null> = {}
  if (field === 'name') {
    if (!value.trim()) {
      toast.value = 'El servicio necesita un nombre.'
      return
    }
    body.name = value.trim()
  } else if (field === 'duration') {
    body.duration = value.trim() || null
  } else if (field === 'notes') {
    body.notes = value.trim() || null
  } else {
    const cents = toCents(value)
    if (cents === undefined) {
      toast.value = 'Escribe un precio válido.'
      return
    }
    body[`price_${field}_cents`] = cents
  }
  try {
    await adminFetch(`/admin/catalog/${item.id}`, { method: 'PATCH', body })
    toast.value = 'Dato actualizado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

async function remove(item: ServiceItem) {
  if (!confirm(`¿Quitar “${item.name}” de la lista?`)) return
  try {
    await adminFetch(`/admin/catalog/${item.id}`, { method: 'DELETE' })
    if (editingId.value === item.id) closeDialog()
    toast.value = 'Servicio quitado de la lista.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

function openInflation() {
  simulating.value = true
  inflationError.value = ''
  selected.value = (catalog.value?.items ?? []).map((item) => item.id)
}

function closeInflation() {
  simulating.value = false
  inflation.percent = ''
  inflation.note = ''
  inflationError.value = ''
  selected.value = []
}

function toggleService(id: string) {
  if (selected.value.includes(id)) {
    selected.value = selected.value.filter((item) => item !== id)
    return
  }
  selected.value = [...selected.value, id]
}

async function applyInflation() {
  const percent = Number(inflation.percent.trim().replace(',', '.'))
  const ids = (catalog.value?.items ?? [])
    .filter((item) => selected.value.includes(item.id) && rowChanges(item))
    .map((item) => item.id)
  if (!Number.isFinite(percent) || percent <= 0 || percent > 100) {
    inflationError.value = 'Escribe un porcentaje mayor que cero y de hasta 100.'
    return
  }
  if (!ids.length) {
    inflationError.value = 'Elige al menos un servicio cuyo precio cambie.'
    return
  }
  inflating.value = true
  inflationError.value = ''
  try {
    await adminFetch('/admin/catalog/inflation', {
      method: 'POST',
      body: { percent, note: inflation.note.trim() || null, service_ids: ids },
    })
    toast.value = `Inflación aplicada a ${ids.length} servicios. Los precios quedaron al peso más cercano.`
    closeInflation()
    await load()
  } catch (error) {
    inflationError.value = adminErrorMessage(error)
  } finally {
    inflating.value = false
  }
}

function percentLabel(hundredths: number) {
  return `${(hundredths / 100).toLocaleString('es-MX', { maximumFractionDigits: 2 })} %`
}

await load()
</script>

<template>
  <div>
    <p class="finance-note">
      Precios en pesos, IVA incluido. N1, N2 y N3 son los tres niveles de la lista. Un servicio
      puede no tener N3. Doble clic cambia un dato. Editar abre el registro completo.
    </p>
    <Teleport to="#admin-head-actions">
      <div v-if="!simulating" class="price-bar-actions">
        <button class="erp-ghost" type="button" @click="openInflation">Aplicar inflación</button>
        <button class="erp-primary" type="button" @click="openDialog(null)">Nuevo servicio</button>
      </div>
    </Teleport>
    <form v-if="simulating" class="finance-form inflation-sim" @submit.prevent="applyInflation">
      <p class="finance-note">
        Escribe el porcentaje y revisa el precio nuevo debajo del actual. Quita la marca de los que
        no quieras cambiar. Al confirmar se actualiza la lista. Las cotizaciones ya hechas no
        cambian.
      </p>
      <label class="admin-field">
        <span>Inflación (%)</span>
        <input v-model="inflation.percent" inputmode="decimal" placeholder="5" />
      </label>
      <label class="admin-field">
        <span>Nota</span>
        <input v-model="inflation.note" placeholder="Opcional" />
      </label>
      <div class="finance-actions">
        <button
          class="erp-ghost"
          type="button"
          @click="selected = (catalog?.items ?? []).map((item) => item.id)"
        >
          Seleccionar todos
        </button>
        <button class="erp-ghost" type="button" @click="selected = []">Quitar todos</button>
        <button class="erp-primary" type="submit" :disabled="inflating || changedCount === 0">
          Confirmar inflación{{ changedCount ? ` (${changedCount})` : '' }}
        </button>
        <button class="erp-ghost" type="button" @click="closeInflation">Volver</button>
      </div>
    </form>
    <p v-if="inflationError" class="admin-error">{{ inflationError }}</p>
    <p v-if="catalog?.adjustments.length" class="erp-muted">
      Último ajuste:
      {{ percentLabel(catalog.adjustments[0].percent_hundredths) }}
      · {{ catalog.adjustments[0].created_at }}
    </p>

    <p v-if="loadError" class="admin-error">{{ loadError }}</p>
    <section v-for="group in groups" :key="group.category" class="price-group">
      <h2>{{ group.category }}</h2>
      <div class="erp-table-wrap">
        <table class="erp-table">
          <thead>
            <tr>
              <th v-if="simulating"><span class="sr-only">Incluir</span></th>
              <th>Servicio</th>
              <th>Duración</th>
              <th>N1</th>
              <th>N2</th>
              <th>N3</th>
              <th v-if="!simulating"><span class="sr-only">Acciones</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in group.items" :key="item.id">
              <td v-if="simulating">
                <input
                  type="checkbox"
                  :checked="selected.includes(item.id)"
                  :aria-label="`Incluir ${item.name}`"
                  @change="toggleService(item.id)"
                />
              </td>
              <td>
                <AdminInlineEdit
                  :text="item.name"
                  label="servicio"
                  :locked="simulating"
                  @save="saveCell(item, 'name', $event)"
                >
                  <strong>{{ item.name }}</strong>
                </AdminInlineEdit>
                <AdminInlineEdit
                  :text="item.notes ?? ''"
                  label="notas"
                  :locked="simulating"
                  @save="saveCell(item, 'notes', $event)"
                >
                  <div class="erp-muted">{{ item.notes || '—' }}</div>
                </AdminInlineEdit>
              </td>
              <td>
                <AdminInlineEdit
                  :text="item.duration ?? ''"
                  label="duración"
                  :locked="simulating"
                  @save="saveCell(item, 'duration', $event)"
                >
                  {{ item.duration || '—' }}
                </AdminInlineEdit>
              </td>
              <td>
                <AdminInlineEdit
                  :text="pesosInput(item.price_n1_cents)"
                  label="precio N1"
                  inputmode="decimal"
                  :locked="simulating"
                  @save="saveCell(item, 'n1', $event)"
                >
                  {{ money(item.price_n1_cents) }}
                </AdminInlineEdit>
                <div v-if="nextPrice(item.price_n1_cents)" class="erp-muted">
                  {{ money(nextPrice(item.price_n1_cents)) }}
                </div>
              </td>
              <td>
                <AdminInlineEdit
                  :text="pesosInput(item.price_n2_cents)"
                  label="precio N2"
                  inputmode="decimal"
                  :locked="simulating"
                  @save="saveCell(item, 'n2', $event)"
                >
                  {{ money(item.price_n2_cents) }}
                </AdminInlineEdit>
                <div v-if="nextPrice(item.price_n2_cents)" class="erp-muted">
                  {{ money(nextPrice(item.price_n2_cents)) }}
                </div>
              </td>
              <td>
                <AdminInlineEdit
                  :text="pesosInput(item.price_n3_cents)"
                  label="precio N3"
                  inputmode="decimal"
                  :locked="simulating"
                  @save="saveCell(item, 'n3', $event)"
                >
                  {{ money(item.price_n3_cents) }}
                </AdminInlineEdit>
                <div v-if="nextPrice(item.price_n3_cents)" class="erp-muted">
                  {{ money(nextPrice(item.price_n3_cents)) }}
                </div>
              </td>
              <td v-if="!simulating">
                <div class="erp-order">
                  <button class="erp-icon" type="button" @click="openDialog(item)">Editar</button>
                  <button class="erp-icon" type="button" @click="remove(item)">Quitar</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <Teleport to="body">
      <div
        v-if="dialogOpen"
        class="admin-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="price-dialog-title"
        @keydown.esc="closeDialog"
      >
        <button
          class="admin-modal-backdrop"
          type="button"
          aria-label="Cancelar"
          @click="closeDialog"
        />
        <form class="admin-modal-panel is-wide" @submit.prevent="save">
          <div class="admin-modal-head">
            <h2 id="price-dialog-title">
              {{ editing ? `Editar ${editing.name}` : 'Nuevo servicio' }}
            </h2>
          </div>
          <div class="price-fields">
            <label class="admin-field">
              <span>Categoría</span>
              <input ref="firstField" v-model="form.category" list="price-categories" required />
              <datalist id="price-categories">
                <option v-for="group in groups" :key="group.category" :value="group.category" />
              </datalist>
            </label>
            <label class="admin-field">
              <span>Servicio</span>
              <input v-model="form.name" required />
            </label>
            <label class="admin-field">
              <span>Duración</span>
              <input v-model="form.duration" />
            </label>
            <label class="admin-field">
              <span>Notas</span>
              <input v-model="form.notes" />
            </label>
            <label class="admin-field">
              <span>Precio N1</span>
              <input v-model="form.n1" inputmode="decimal" placeholder="Vacío si no aplica" />
            </label>
            <label class="admin-field">
              <span>Precio N2</span>
              <input v-model="form.n2" inputmode="decimal" />
            </label>
            <label class="admin-field">
              <span>Precio N3</span>
              <input v-model="form.n3" inputmode="decimal" />
            </label>
          </div>
          <p v-if="formError" class="admin-error">{{ formError }}</p>
          <div class="price-dialog-actions">
            <button class="erp-ghost" type="button" :disabled="saving" @click="closeDialog">
              Cancelar
            </button>
            <button class="erp-primary" type="submit" :disabled="saving">
              {{ saving ? 'Guardando…' : 'Guardar' }}
            </button>
          </div>
        </form>
      </div>
    </Teleport>
  </div>
</template>
