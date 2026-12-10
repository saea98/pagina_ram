<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

interface Client {
  id: string
  name: string
  level: number
}
interface Line {
  service_id: string | null
  name: string
  quantity: number
  unit_cents: number
  notes: string | null
  subtotal_cents?: number
}
interface Quote {
  id: string
  number: string
  client_id: string | null
  client_name: string
  project_name: string
  level: number
  discount_hundredths: number
  issued_on: string
  valid_days: number
  notes: string | null
  lines: Line[]
  subtotal_cents: number
  discount_cents: number
  total_cents: number
}
interface ServiceItem {
  id: string
  category: string
  name: string
  notes: string | null
  price_n1_cents: number | null
  price_n2_cents: number | null
  price_n3_cents: number | null
}
interface DraftLine {
  service_id: string
  name: string
  quantity: string
  unit: string
  notes: string
}

const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const toast = useState('admin-toast', () => '')
const quotes = ref<Quote[]>([])
const clients = ref<Client[]>([])
const services = ref<ServiceItem[]>([])
const loadError = ref('')
const formError = ref('')
const saving = ref(false)
const dialogOpen = ref(false)
const editingId = ref('')
const clientName = ref('')
const newLevel = ref('2')
const firstField = ref<HTMLInputElement | null>(null)
const draft = reactive({
  project_name: '',
  level: '2',
  discount: '0',
  issued_on: '',
  valid_days: '15',
  notes: '',
  lines: [] as DraftLine[],
})

const editing = computed(() => quotes.value.find((item) => item.id === editingId.value) ?? null)
const matchedClient = computed(() => {
  const name = clientName.value.trim().toLocaleLowerCase('es-MX')
  if (!name) return null
  return clients.value.find((item) => item.name.trim().toLocaleLowerCase('es-MX') === name) ?? null
})
const preview = computed(() => {
  const lines = draft.lines.map((line) => {
    const quantity = Number(line.quantity)
    const unit = toCents(line.unit)
    const subtotal = unit == null || !Number.isInteger(quantity) ? 0 : quantity * unit
    return { ...line, subtotal }
  })
  const subtotal = lines.reduce((sum, line) => sum + line.subtotal, 0)
  const percent = Number(draft.discount.replace(',', '.'))
  const discount = Number.isFinite(percent) ? Math.round((subtotal * percent) / 100) : 0
  return { lines, subtotal, discount, total: subtotal - discount }
})

function money(cents: number) {
  return pesos.format(cents / 100)
}

function toCents(value: string) {
  const text = value.trim().replace(',', '.')
  if (!text) return null
  const amount = Number(text)
  if (!Number.isFinite(amount) || amount < 0) return null
  return Math.round(amount * 100)
}

function today() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(new Date())
}

function priceOf(service: ServiceItem, level: string) {
  if (level === '1') return service.price_n1_cents
  if (level === '2') return service.price_n2_cents
  return service.price_n3_cents
}

function blankLine(): DraftLine {
  return { service_id: '', name: '', quantity: '1', unit: '', notes: '' }
}

function resetDraft() {
  editingId.value = ''
  clientName.value = ''
  newLevel.value = '2'
  draft.project_name = ''
  draft.level = '2'
  draft.discount = '0'
  draft.issued_on = today()
  draft.valid_days = '15'
  draft.notes = ''
  draft.lines = [blankLine()]
  formError.value = ''
}

async function load() {
  loadError.value = ''
  try {
    const [report, catalog] = await Promise.all([
      adminFetch<{ items: Quote[]; clients: Client[] }>('/admin/quotes'),
      adminFetch<{ items: ServiceItem[] }>('/admin/catalog'),
    ])
    quotes.value = report.items
    clients.value = report.clients
    services.value = catalog.items
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

function onClientName(event: Event) {
  const value = event.target instanceof HTMLInputElement ? event.target.value : ''
  const name = value.trim().toLocaleLowerCase('es-MX')
  if (!name) return
  const client = clients.value.find((item) => item.name.trim().toLocaleLowerCase('es-MX') === name)
  if (!client) return
  draft.level = String(client.level)
}

async function openDialog(quote: Quote | null) {
  if (quote) startEdit(quote)
  else resetDraft()
  dialogOpen.value = true
  await nextTick()
  firstField.value?.focus()
}

function closeDialog() {
  if (saving.value) return
  dialogOpen.value = false
  resetDraft()
}

function onService(line: DraftLine) {
  const service = services.value.find((item) => item.id === line.service_id)
  if (!service) return
  line.name = service.name
  const cents = priceOf(service, draft.level)
  line.unit = cents == null ? '' : String(cents / 100)
  if (!line.notes && service.notes) line.notes = service.notes
}

function startEdit(quote: Quote) {
  editingId.value = quote.id
  clientName.value = quote.client_name
  draft.project_name = quote.project_name
  draft.level = String(quote.level)
  draft.discount = String(quote.discount_hundredths / 100)
  draft.issued_on = quote.issued_on
  draft.valid_days = String(quote.valid_days)
  draft.notes = quote.notes ?? ''
  draft.lines = quote.lines.map((line) => ({
    service_id: line.service_id ?? '',
    name: line.name,
    quantity: String(line.quantity),
    unit: String(line.unit_cents / 100),
    notes: line.notes ?? '',
  }))
  formError.value = ''
}

async function ensureClient() {
  const typed = clientName.value.trim()
  const existing = matchedClient.value
  if (existing) return { id: existing.id, name: existing.name }
  const created = await adminFetch<{ id: string }>('/admin/clients', {
    method: 'POST',
    body: { name: typed, level: Number(newLevel.value) },
  })
  clients.value = [
    ...clients.value,
    { id: created.id, name: typed, level: Number(newLevel.value) },
  ].sort((a, b) => a.name.localeCompare(b.name, 'es'))
  return { id: created.id, name: typed }
}

async function save() {
  if (!clientName.value.trim() || !draft.project_name.trim()) {
    formError.value = 'Elige un cliente o escribe uno nuevo, y el proyecto.'
    return
  }
  const lines = []
  for (const line of draft.lines) {
    const quantity = Number(line.quantity)
    const unit = toCents(line.unit)
    if (!line.name.trim() || !Number.isInteger(quantity) || quantity < 1 || unit == null) {
      formError.value = 'Cada renglón necesita servicio, cantidad y precio.'
      return
    }
    lines.push({
      service_id: line.service_id || null,
      name: line.name.trim(),
      quantity,
      unit_cents: unit,
      notes: line.notes.trim() || null,
    })
  }
  const discount = Number(draft.discount.replace(',', '.'))
  if (!Number.isFinite(discount) || discount < 0 || discount > 100) {
    formError.value = 'El descuento va de 0 a 100.'
    return
  }
  saving.value = true
  formError.value = ''
  try {
    const client = await ensureClient()
    const body = {
      client_id: client.id,
      client_name: client.name,
      project_name: draft.project_name.trim(),
      level: Number(draft.level),
      discount_percent: discount,
      issued_on: draft.issued_on,
      valid_days: Number(draft.valid_days),
      notes: draft.notes.trim() || null,
      lines,
    }
    const quoteId = editing.value?.id
    if (quoteId) {
      await adminFetch(`/admin/quotes/${quoteId}`, { method: 'PUT', body })
      toast.value = 'Cotización actualizada.'
    } else {
      const created = await adminFetch<{ id: string }>('/admin/quotes', { method: 'POST', body })
      toast.value = 'Cotización creada.'
      editingId.value = created.id
    }
    await load()
    const saved = quotes.value.find((item) => item.id === editingId.value)
    if (saved) startEdit(saved)
    dialogOpen.value = false
  } catch (error) {
    formError.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

function printQuote() {
  window.print()
}

resetDraft()
await load()
</script>

<template>
  <div>
    <p class="finance-note no-print">
      El precio sale de la lista según el nivel del cliente. Se puede ajustar en la cotización antes
      de guardarla.
    </p>
    <p v-if="loadError" class="admin-error no-print">{{ loadError }}</p>
    <Teleport to="#admin-head-actions">
      <button class="erp-primary" type="button" @click="openDialog(null)">Nueva cotización</button>
    </Teleport>

    <div v-if="quotes.length" class="erp-table-wrap no-print">
      <table class="erp-table">
        <thead>
          <tr>
            <th>Número</th>
            <th>Cliente</th>
            <th>Proyecto</th>
            <th>Nivel</th>
            <th>Total</th>
            <th><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="quote in quotes" :key="quote.id">
            <td>
              <strong>{{ quote.number }}</strong>
            </td>
            <td>{{ quote.client_name }}</td>
            <td>{{ quote.project_name }}</td>
            <td>N{{ quote.level }}</td>
            <td>{{ money(quote.total_cents) }}</td>
            <td>
              <button class="erp-icon" type="button" @click="openDialog(quote)">Abrir</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <Teleport to="body">
      <div
        v-if="dialogOpen"
        class="admin-modal no-print"
        role="dialog"
        aria-modal="true"
        aria-labelledby="quote-dialog-title"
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
            <h2 id="quote-dialog-title">
              {{ editing ? editing.number : 'Nueva cotización' }}
            </h2>
          </div>
          <div class="quote-fields">
            <label class="admin-field">
              <span>Cliente</span>
              <input
                ref="firstField"
                v-model="clientName"
                list="quote-clients"
                autocomplete="off"
                required
                @input="onClientName"
              />
              <datalist id="quote-clients">
                <option v-for="client in clients" :key="client.id" :value="client.name">
                  N{{ client.level }}
                </option>
              </datalist>
            </label>
            <label v-if="clientName.trim() && !matchedClient" class="admin-field quote-level">
              <span>Nivel</span>
              <select v-model="newLevel" @change="draft.level = newLevel">
                <option value="1">N1</option>
                <option value="2">N2</option>
                <option value="3">N3</option>
              </select>
            </label>
            <label class="admin-field">
              <span>Proyecto</span>
              <input v-model="draft.project_name" required />
            </label>
            <label class="admin-field">
              <span>Lista de precios</span>
              <select v-model="draft.level">
                <option value="1">N1</option>
                <option value="2">N2</option>
                <option value="3">N3</option>
              </select>
            </label>
            <label class="admin-field">
              <span>Fecha</span>
              <input v-model="draft.issued_on" type="date" required />
            </label>
            <label class="admin-field">
              <span>Validez (días)</span>
              <input v-model="draft.valid_days" type="number" min="1" max="365" required />
            </label>
            <label class="admin-field">
              <span>Descuento (%)</span>
              <input v-model="draft.discount" inputmode="decimal" />
            </label>
          </div>

          <div v-for="(line, index) in draft.lines" :key="index" class="finance-entry">
            <label class="admin-field">
              <span>Servicio de la lista</span>
              <select v-model="line.service_id" @change="onService(line)">
                <option value="">Escribirlo</option>
                <option v-for="service in services" :key="service.id" :value="service.id">
                  {{ service.category }} · {{ service.name }}
                </option>
              </select>
            </label>
            <label class="admin-field">
              <span>Concepto</span>
              <input v-model="line.name" required />
            </label>
            <label class="admin-field">
              <span>Cantidad</span>
              <input v-model="line.quantity" type="number" min="1" required />
            </label>
            <label class="admin-field">
              <span>Precio unitario</span>
              <input v-model="line.unit" inputmode="decimal" required />
            </label>
            <label class="admin-field">
              <span>Notas</span>
              <input v-model="line.notes" />
            </label>
            <button class="erp-ghost" type="button" @click="draft.lines.splice(index, 1)">
              Quitar renglón
            </button>
          </div>
          <button
            class="erp-ghost quote-add-line"
            type="button"
            @click="draft.lines.push(blankLine())"
          >
            Agregar renglón
          </button>
          <label class="admin-field quote-notes">
            <span>Notas de la cotización</span>
            <textarea v-model="draft.notes" rows="2" />
          </label>
          <p v-if="formError" class="admin-error">{{ formError }}</p>
          <div class="price-dialog-actions">
            <button class="erp-ghost quote-print" type="button" @click="printQuote">
              Imprimir
            </button>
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

    <div v-if="editing" class="quote-print-bar no-print">
      <button class="erp-ghost" type="button" @click="printQuote">Imprimir</button>
    </div>
    <article v-if="dialogOpen || editing" class="quote-sheet">
      <p class="quote-brand">Cherry Studios</p>
      <h2>Cotización</h2>
      <p>
        <strong>Cliente:</strong>
        {{ matchedClient?.name || clientName.trim() || '—' }}
      </p>
      <p><strong>Proyecto:</strong> {{ draft.project_name || '—' }}</p>
      <p><strong>Número:</strong> {{ editing?.number || 'Se asigna al guardar' }}</p>
      <p><strong>Fecha:</strong> {{ draft.issued_on }}</p>
      <p><strong>Validez:</strong> {{ draft.valid_days }} días</p>
      <table class="erp-table">
        <thead>
          <tr>
            <th>Servicio</th>
            <th>Cantidad</th>
            <th>Precio unitario</th>
            <th>Subtotal</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(line, index) in preview.lines" :key="index">
            <td>
              {{ line.name || '—' }}
              <div v-if="line.notes" class="erp-muted">{{ line.notes }}</div>
            </td>
            <td>{{ line.quantity }}</td>
            <td>{{ line.unit || '—' }}</td>
            <td>{{ money(line.subtotal) }}</td>
          </tr>
        </tbody>
      </table>
      <p><strong>Subtotal:</strong> {{ money(preview.subtotal) }}</p>
      <p><strong>Descuento:</strong> {{ money(preview.discount) }}</p>
      <p><strong>Total:</strong> {{ money(preview.total) }}</p>
      <p class="finance-note">
        Cotización válida por {{ draft.valid_days }} días. El método de pago y los plazos se
        estipulan en el contrato de prestación de servicios, por acuerdo del estudio y el cliente.
      </p>
    </article>
  </div>
</template>
