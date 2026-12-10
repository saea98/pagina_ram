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
  duration: string | null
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
  level: string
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
const openLine = ref(-1)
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

function sheetMoney(cents: number) {
  const whole = cents % 100 === 0
  return (cents / 100).toLocaleString('es-MX', {
    style: 'currency',
    currency: 'MXN',
    minimumFractionDigits: whole ? 0 : 2,
    maximumFractionDigits: whole ? 0 : 2,
  })
}

function longDate(value: string) {
  const [year, month, day] = value.split('-').map(Number)
  if (!year || !month || !day) return value || '—'
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(year, month - 1, day))
}

function durationOf(serviceId: string) {
  return services.value.find((item) => item.id === serviceId)?.duration?.trim() ?? ''
}

function priced(value: string) {
  const cents = toCents(value)
  return cents == null ? '—' : sheetMoney(cents)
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
  return { service_id: '', name: '', quantity: '1', unit: '', notes: '', level: draft.level }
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
  openLine.value = -1
  resetDraft()
}

function suggestions(line: DraftLine) {
  const query = line.name.trim().toLocaleLowerCase('es-MX')
  return services.value.filter((service) => {
    if (!query) return true
    return `${service.category} ${service.name}`.toLocaleLowerCase('es-MX').includes(query)
  })
}

function applyServicePrice(line: DraftLine) {
  const service = services.value.find((item) => item.id === line.service_id)
  if (!service) return
  const cents = priceOf(service, line.level)
  line.unit = cents == null ? '' : String(cents / 100)
}

function pickService(line: DraftLine, service: ServiceItem) {
  line.service_id = service.id
  line.name = service.name
  applyServicePrice(line)
  if (!line.notes && service.notes) line.notes = service.notes
  openLine.value = -1
}

function setLineLevel(line: DraftLine, level: string) {
  line.level = level
  applyServicePrice(line)
}

function priceLabel(service: ServiceItem, level: string) {
  const cents = priceOf(service, level)
  return cents == null ? '—' : sheetMoney(cents)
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
    level: String(quote.level),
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
        class="admin-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="quote-dialog-title"
        @keydown.esc="closeDialog"
      >
        <button
          class="admin-modal-backdrop no-print"
          type="button"
          aria-label="Cancelar"
          @click="closeDialog"
        />
        <form class="admin-modal-panel quote-preview" @submit.prevent="save">
          <article class="quote-sheet">
            <header class="quote-mast">
              <img src="/brand/logo-cherries.png" alt="" width="44" height="38" />
              <div class="quote-titles">
                <p class="quote-brand">Cherry Studios</p>
                <p id="quote-dialog-title" class="quote-kicker">
                  Cotización {{ editing?.number || '' }}
                </p>
              </div>
            </header>
            <dl class="quote-meta">
              <div>
                <dt>Cliente</dt>
                <dd>
                  <input
                    ref="firstField"
                    v-model="clientName"
                    class="quote-edit"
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
                </dd>
              </div>
              <div>
                <dt>Proyecto</dt>
                <dd>
                  <input v-model="draft.project_name" class="quote-edit" required />
                </dd>
              </div>
              <div>
                <dt>Número</dt>
                <dd>{{ editing?.number || 'Se asigna al guardar' }}</dd>
              </div>
              <div>
                <dt>Fecha</dt>
                <dd class="quote-date">
                  <span>{{ longDate(draft.issued_on) }}</span>
                  <input v-model="draft.issued_on" class="no-print" type="date" required />
                </dd>
              </div>
              <div>
                <dt>Validez</dt>
                <dd class="quote-days">
                  <input
                    v-model="draft.valid_days"
                    class="quote-edit"
                    type="number"
                    min="1"
                    max="365"
                    required
                  />
                  <span>días</span>
                </dd>
              </div>
            </dl>
            <div class="quote-tools no-print">
              <label v-if="clientName.trim() && !matchedClient">
                Nivel del cliente
                <select v-model="newLevel" @change="draft.level = newLevel">
                  <option value="1">N1</option>
                  <option value="2">N2</option>
                  <option value="3">N3</option>
                </select>
              </label>
              <label>
                Lista de precios
                <select v-model="draft.level">
                  <option value="1">N1</option>
                  <option value="2">N2</option>
                  <option value="3">N3</option>
                </select>
              </label>
            </div>
            <table class="quote-table">
              <thead>
                <tr>
                  <th>Servicio</th>
                  <th>Duración estimada</th>
                  <th>Cantidad</th>
                  <th>Precio</th>
                  <th>Notas</th>
                  <th class="no-print"><span class="sr-only">Quitar</span></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(line, index) in draft.lines" :key="index">
                  <td class="quote-service">
                    <input
                      v-model="line.name"
                      class="quote-edit"
                      required
                      autocomplete="off"
                      @focus="openLine = index"
                      @blur="openLine = -1"
                    />
                    <div class="quote-levels no-print" role="group" aria-label="Nivel de precio">
                      <button
                        v-for="level in ['1', '2', '3']"
                        :key="level"
                        type="button"
                        :class="{ 'is-on': line.level === level }"
                        @mousedown.prevent="setLineLevel(line, level)"
                      >
                        N{{ level }}
                      </button>
                    </div>
                    <ul v-if="openLine === index" class="quote-suggest no-print" role="listbox">
                      <li v-for="service in suggestions(line)" :key="service.id">
                        <button type="button" @mousedown.prevent="pickService(line, service)">
                          <strong>{{ service.category }} · {{ service.name }}</strong>
                          <em>{{ priceLabel(service, line.level) }}</em>
                        </button>
                      </li>
                      <li v-if="!suggestions(line).length" class="quote-suggest-empty">
                        Sin coincidencias
                      </li>
                    </ul>
                  </td>
                  <td>{{ durationOf(line.service_id) || '—' }}</td>
                  <td>
                    <input
                      v-model="line.quantity"
                      class="quote-edit"
                      type="number"
                      min="1"
                      required
                    />
                  </td>
                  <td>
                    <span class="quote-peso">$</span>
                    <input v-model="line.unit" class="quote-edit" inputmode="decimal" required />
                  </td>
                  <td>
                    <textarea v-model="line.notes" class="quote-edit" rows="2" placeholder=" " />
                  </td>
                  <td class="no-print">
                    <button
                      class="quote-remove"
                      type="button"
                      aria-label="Quitar renglón"
                      @click="draft.lines.splice(index, 1)"
                    >
                      ×
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
            <button
              class="erp-ghost quote-add-line no-print"
              type="button"
              @click="draft.lines.push(blankLine())"
            >
              Agregar renglón
            </button>
            <div class="quote-totals">
              <p v-if="preview.discount">
                <span>Subtotal</span>
                <strong>{{ sheetMoney(preview.subtotal) }}</strong>
              </p>
              <p class="quote-discount no-print">
                <span>Descuento (%)</span>
                <input v-model="draft.discount" class="quote-edit" inputmode="decimal" />
              </p>
              <p v-if="preview.discount">
                <span>Descuento</span>
                <strong>{{ sheetMoney(preview.discount) }}</strong>
              </p>
              <p class="is-total">
                <span>Total</span>
                <strong>{{ sheetMoney(preview.total) }}</strong>
              </p>
            </div>
            <textarea
              v-model="draft.notes"
              class="quote-edit quote-extra"
              rows="2"
              placeholder="Notas de la cotización"
            />
            <footer class="quote-fine">
              <p>Precios en pesos mexicanos (MXN), IVA incluido.</p>
              <p>
                Cotización válida por {{ draft.valid_days }} días. El método de pago y los plazos se
                estipulan en el contrato de prestación de servicios, por acuerdo del estudio y el
                cliente.
              </p>
              <p>
                Las jornadas incluidas son para grabación. La composición y los arreglos solo están
                incluidos en los paquetes de Línea A.
              </p>
              <p>
                Los paquetes de EP y álbum incluyen grabación de voces y de instrumentos como
                guitarra y bajo. Los proyectos con batería acústica o banda completa en vivo se
                cotizan por separado. Las jornadas adicionales se cobran a tarifa de jornada.
              </p>
              <p>
                En los servicios que incluyen composición o beat making, el estudio participa como
                coautor de la obra. Los porcentajes de composición y la propiedad del máster se
                definen en contrato.
              </p>
            </footer>
          </article>
          <p v-if="formError" class="admin-error no-print">{{ formError }}</p>
          <div class="price-dialog-actions no-print">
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

    <div v-if="editing && !dialogOpen" class="quote-print-bar no-print">
      <button class="erp-ghost" type="button" @click="printQuote">Imprimir</button>
    </div>
    <article v-if="editing && !dialogOpen" class="quote-sheet">
      <header class="quote-mast">
        <img src="/brand/logo-cherries.png" alt="" width="44" height="38" />
        <div class="quote-titles">
          <p class="quote-brand">Cherry Studios</p>
          <p class="quote-kicker">Cotización {{ editing?.number || '' }}</p>
        </div>
      </header>
      <dl class="quote-meta">
        <div>
          <dt>Cliente</dt>
          <dd>{{ matchedClient?.name || clientName.trim() || '—' }}</dd>
        </div>
        <div>
          <dt>Proyecto</dt>
          <dd>{{ draft.project_name || '—' }}</dd>
        </div>
        <div>
          <dt>Número</dt>
          <dd>{{ editing?.number || 'Se asigna al guardar' }}</dd>
        </div>
        <div>
          <dt>Fecha</dt>
          <dd>{{ longDate(draft.issued_on) }}</dd>
        </div>
        <div>
          <dt>Validez</dt>
          <dd>{{ draft.valid_days }} días</dd>
        </div>
      </dl>
      <table class="quote-table">
        <thead>
          <tr>
            <th>Servicio</th>
            <th>Duración estimada</th>
            <th>Cantidad</th>
            <th>Precio</th>
            <th>Notas</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(line, index) in preview.lines" :key="index">
            <td class="quote-service">{{ line.name || '—' }}</td>
            <td>{{ durationOf(line.service_id) || '—' }}</td>
            <td>{{ line.quantity || '—' }}</td>
            <td>{{ priced(line.unit) }}</td>
            <td>{{ line.notes || '—' }}</td>
          </tr>
        </tbody>
      </table>
      <div class="quote-totals">
        <p v-if="preview.discount">
          <span>Subtotal</span>
          <strong>{{ sheetMoney(preview.subtotal) }}</strong>
        </p>
        <p v-if="preview.discount">
          <span>Descuento</span>
          <strong>{{ sheetMoney(preview.discount) }}</strong>
        </p>
        <p class="is-total">
          <span>Total</span>
          <strong>{{ sheetMoney(preview.total) }}</strong>
        </p>
      </div>
      <p v-if="draft.notes.trim()" class="quote-extra">{{ draft.notes }}</p>
      <footer class="quote-fine">
        <p>Precios en pesos mexicanos (MXN), IVA incluido.</p>
        <p>
          Cotización válida por {{ draft.valid_days }} días. El método de pago y los plazos se
          estipulan en el contrato de prestación de servicios, por acuerdo del estudio y el cliente.
        </p>
        <p>
          Las jornadas incluidas son para grabación. La composición y los arreglos solo están
          incluidos en los paquetes de Línea A.
        </p>
        <p>
          Los paquetes de EP y álbum incluyen grabación de voces y de instrumentos como guitarra y
          bajo. Los proyectos con batería acústica o banda completa en vivo se cotizan por separado.
          Las jornadas adicionales se cobran a tarifa de jornada.
        </p>
        <p>
          En los servicios que incluyen composición o beat making, el estudio participa como coautor
          de la obra. Los porcentajes de composición y la propiedad del máster se definen en
          contrato.
        </p>
      </footer>
    </article>
  </div>
</template>
