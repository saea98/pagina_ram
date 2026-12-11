<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

type PartnerKey = 'chemita' | 'ramzy'
type Kind = 'income' | 'expense'

interface Entry {
  id: string
  kind: Kind
  amount_cents: number
  after_iva_cents: number | null
  occurred_on: string
  partner: PartnerKey
  concept: string
}

interface Project {
  id: string
  name: string
  client_name: string | null
  income_cents: number
  after_iva_cents: number
  expense_cents: number
  profit_cents: number
  savings_cents: number
  share_cents: Record<PartnerKey, number>
  entries: Entry[]
}

interface Side {
  collected_cents: number
  expenses_cents: number
  after_iva_cents: number
  rate_label: string
  isr_cents: number
  share_cents: number
  net_cents: number
  above_cap: boolean
}

interface FinanceMonth {
  month: string
  partners: { key: PartnerKey; name: string; full_name: string }[]
  projects: Project[]
  settlement: {
    income_cents: number
    iva_cents: number
    after_iva_cents: number
    expense_cents: number
    profit_cents: number
    savings_cents: number
    sides: Record<PartnerKey, Side>
    summary: string
    warnings: string[]
  }
}

const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const toast = useState('admin-toast', () => '')

function mexicoToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(new Date())
}

const month = ref(mexicoToday().slice(0, 7))
const report = ref<FinanceMonth | null>(null)
const loadError = ref('')
const openId = ref('')
const creating = ref(false)
const saving = ref(false)
const projectName = ref('')
const clientName = ref('')
const draft = reactive({
  kind: 'income' as Kind,
  amount: '',
  occurred_on: mexicoToday(),
  partner: 'chemita' as PartnerKey,
  concept: '',
})

const active = computed(() => report.value?.projects.filter((item) => item.entries.length) ?? [])
const idle = computed(() => report.value?.projects.filter((item) => !item.entries.length) ?? [])
const openProject = computed(
  () => report.value?.projects.find((item) => item.id === openId.value) ?? null,
)

function money(cents: number) {
  return pesos.format(cents / 100)
}

function when(iso: string) {
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(`${iso}T00:00:00Z`))
}

function partnerName(key: PartnerKey) {
  return report.value?.partners.find((item) => item.key === key)?.name ?? key
}

async function load() {
  loadError.value = ''
  try {
    report.value = await adminFetch<FinanceMonth>('/admin/finance', {
      query: { month: month.value },
    })
    if (openId.value && !report.value.projects.some((item) => item.id === openId.value)) {
      openId.value = ''
    }
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

function toggle(id: string) {
  openId.value = openId.value === id ? '' : id
  if (openId.value) draft.occurred_on = defaultDate()
}

function defaultDate() {
  const today = mexicoToday()
  return today.startsWith(month.value) ? today : `${month.value}-01`
}

async function createProject() {
  const name = projectName.value.trim()
  if (!name) {
    toast.value = 'Escribe el nombre del proyecto.'
    return
  }
  saving.value = true
  try {
    await adminFetch('/admin/finance/projects', {
      method: 'POST',
      body: {
        name,
        ...(clientName.value.trim() ? { client_name: clientName.value.trim() } : {}),
      },
    })
    projectName.value = ''
    clientName.value = ''
    creating.value = false
    toast.value = 'Proyecto listo. Anota el primer movimiento.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function removeProject(project: Project) {
  if (!confirm(`¿Quitar “${project.name}” y sus movimientos?`)) return
  saving.value = true
  try {
    await adminFetch(`/admin/finance/projects/${project.id}`, { method: 'DELETE' })
    if (openId.value === project.id) openId.value = ''
    toast.value = 'Proyecto quitado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function addEntry() {
  const project = openProject.value
  if (!project) return
  const amount = draft.amount.trim().replace(/\s/g, '').replace(',', '.')
  if (!amount) {
    toast.value = 'Escribe el monto.'
    return
  }
  if (!draft.concept.trim()) {
    toast.value = 'Escribe un concepto.'
    return
  }
  saving.value = true
  try {
    await adminFetch(`/admin/finance/projects/${project.id}/entries`, {
      method: 'POST',
      body: {
        kind: draft.kind,
        amount,
        occurred_on: draft.occurred_on,
        partner: draft.partner,
        concept: draft.concept.trim(),
      },
    })
    const target = draft.occurred_on.slice(0, 7)
    draft.amount = ''
    draft.concept = ''
    toast.value = 'Movimiento anotado.'
    if (target !== month.value) month.value = target
    else await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function removeEntry(entry: Entry) {
  if (!confirm('¿Quitar este movimiento?')) return
  saving.value = true
  try {
    await adminFetch(`/admin/finance/entries/${entry.id}`, { method: 'DELETE' })
    toast.value = 'Movimiento quitado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

watch(month, () => {
  void load()
})

await load()
</script>

<template>
  <div>
    <p class="finance-note">
      Anota el precio, que ya incluye IVA, y cada gasto. El indicador muestra lo que queda al quitar
      el 16 %. De la ganancia se aparta el 10 % y el resto se parte en dos. El ISR de RESICO se
      resta de las dos mitades. Si solo uno cobró, ese impuesto es uno solo y se reparte; no se
      vuelve a descontar al depositarle al otro.
    </p>

    <div class="erp-toolbar finance-toolbar">
      <label class="admin-field">
        <span>Mes</span>
        <input v-model="month" type="month" />
      </label>
      <button class="erp-primary" type="button" @click="creating = !creating">
        Nuevo proyecto
      </button>
    </div>

    <form v-if="creating" class="finance-form" @submit.prevent="createProject">
      <label class="admin-field">
        <span>Proyecto</span>
        <input v-model="projectName" type="text" maxlength="160" required />
      </label>
      <label class="admin-field">
        <span>Cliente</span>
        <input v-model="clientName" type="text" maxlength="160" />
      </label>
      <button class="erp-primary" type="submit" :disabled="saving">Crear</button>
    </form>

    <p v-if="loadError" class="admin-error">{{ loadError }}</p>

    <template v-if="report">
      <section class="admin-stats dash-kpis">
        <article class="admin-stat">
          <span>Cobrado</span>
          <b>{{ money(report.settlement.income_cents) }}</b>
          <small v-if="report.settlement.income_cents">
            Queda {{ money(report.settlement.after_iva_cents) }} sin el IVA
          </small>
        </article>
        <article class="admin-stat">
          <span>Gastos</span>
          <b>{{ money(report.settlement.expense_cents) }}</b>
        </article>
        <article class="admin-stat">
          <span>Ganancia</span>
          <b :class="{ 'is-loss': report.settlement.profit_cents < 0 }">
            {{ money(report.settlement.profit_cents) }}
          </b>
        </article>
        <article class="admin-stat">
          <span>Ahorro 10 %</span>
          <b>{{ money(report.settlement.savings_cents) }}</b>
        </article>
      </section>

      <section class="finance-people">
        <article v-for="partner in report.partners" :key="partner.key" class="finance-person">
          <h2>{{ partner.name }}</h2>
          <p>{{ partner.full_name }}</p>
          <dl>
            <dt>Cobrado</dt>
            <dd>{{ money(report.settlement.sides[partner.key].collected_cents) }}</dd>
            <dt>Queda sin IVA</dt>
            <dd>{{ money(report.settlement.sides[partner.key].after_iva_cents) }}</dd>
            <dt>Tasa RESICO</dt>
            <dd>{{ report.settlement.sides[partner.key].rate_label }}</dd>
            <dt>Su parte del ISR</dt>
            <dd>{{ money(report.settlement.sides[partner.key].isr_cents) }}</dd>
            <dt>Mitad antes de ISR</dt>
            <dd :class="{ 'is-loss': report.settlement.sides[partner.key].share_cents < 0 }">
              {{ money(report.settlement.sides[partner.key].share_cents) }}
            </dd>
            <dt>Le queda</dt>
            <dd :class="{ 'is-loss': report.settlement.sides[partner.key].net_cents < 0 }">
              {{ money(report.settlement.sides[partner.key].net_cents) }}
            </dd>
          </dl>
        </article>
      </section>

      <p class="finance-transfer">{{ report.settlement.summary }}</p>
      <p v-for="warning in report.settlement.warnings" :key="warning" class="admin-error">
        {{ warning }}
      </p>

      <h2>Proyectos del mes</h2>
      <p v-if="!active.length" class="admin-hint">Este mes todavía no hay movimientos.</p>
      <div v-else class="erp-table-wrap">
        <table class="erp-table">
          <thead>
            <tr>
              <th>Proyecto</th>
              <th>Ingresos</th>
              <th>Queda sin IVA</th>
              <th>Gastos</th>
              <th>Ganancia</th>
              <th>Ahorro</th>
              <th>Mitad Chemita</th>
              <th>Mitad Ramzy</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="project in active"
              :key="project.id"
              class="is-link"
              :class="{ 'is-open': openId === project.id }"
              @click="toggle(project.id)"
            >
              <td>
                <strong>{{ project.name }}</strong>
                <div v-if="project.client_name" class="erp-muted">{{ project.client_name }}</div>
              </td>
              <td>{{ money(project.income_cents) }}</td>
              <td>{{ money(project.after_iva_cents) }}</td>
              <td>{{ money(project.expense_cents) }}</td>
              <td :class="{ 'is-loss': project.profit_cents < 0 }">
                {{ money(project.profit_cents) }}
              </td>
              <td>{{ money(project.savings_cents) }}</td>
              <td>{{ money(project.share_cents.chemita) }}</td>
              <td>{{ money(project.share_cents.ramzy) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <template v-if="idle.length">
        <h2>Sin movimientos este mes</h2>
        <div class="erp-table-wrap">
          <table class="erp-table">
            <tbody>
              <tr
                v-for="project in idle"
                :key="project.id"
                class="is-link"
                :class="{ 'is-open': openId === project.id }"
                @click="toggle(project.id)"
              >
                <td>
                  <strong>{{ project.name }}</strong>
                  <div v-if="project.client_name" class="erp-muted">{{ project.client_name }}</div>
                </td>
                <td class="erp-muted">Anotar ingreso o gasto</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <section v-if="openProject" class="finance-person">
        <h2>{{ openProject.name }}</h2>
        <p v-if="!openProject.entries.length">Todavía no hay movimientos en este mes.</p>
        <div v-else class="erp-table-wrap">
          <table class="erp-table">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Concepto</th>
                <th>Quién</th>
                <th>Monto</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="entry in openProject.entries" :key="entry.id">
                <td>{{ when(entry.occurred_on) }}</td>
                <td>{{ entry.concept }}</td>
                <td>
                  {{ partnerName(entry.partner) }}
                  {{ entry.kind === 'income' ? 'cobró' : 'pagó' }}
                </td>
                <td :class="{ 'is-loss': entry.kind === 'expense' }">
                  {{ entry.kind === 'expense' ? '−' : '' }}{{ money(entry.amount_cents) }}
                  <div v-if="entry.after_iva_cents != null" class="erp-muted">
                    Queda {{ money(entry.after_iva_cents) }}
                  </div>
                </td>
                <td>
                  <button
                    class="erp-icon erp-danger"
                    type="button"
                    :disabled="saving"
                    @click="removeEntry(entry)"
                  >
                    Quitar
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <form class="finance-entry" @submit.prevent="addEntry">
          <label class="admin-field">
            <span>Tipo</span>
            <select v-model="draft.kind">
              <option value="income">Ingreso</option>
              <option value="expense">Gasto</option>
            </select>
          </label>
          <label class="admin-field">
            <span>Concepto</span>
            <input v-model="draft.concept" type="text" maxlength="180" />
          </label>
          <label class="admin-field">
            <span>{{ draft.kind === 'income' ? 'Precio con IVA' : 'Monto' }}</span>
            <input v-model="draft.amount" type="text" inputmode="decimal" placeholder="1500.00" />
          </label>
          <label class="admin-field">
            <span>{{ draft.kind === 'income' ? 'Quién lo cobró' : 'Quién lo pagó' }}</span>
            <select v-model="draft.partner">
              <option v-for="partner in report.partners" :key="partner.key" :value="partner.key">
                {{ partner.name }}
              </option>
            </select>
          </label>
          <label class="admin-field">
            <span>Fecha</span>
            <input v-model="draft.occurred_on" type="date" required />
          </label>
          <button class="erp-primary" type="submit" :disabled="saving">Anotar</button>
        </form>
        <div class="finance-actions">
          <button
            class="erp-icon erp-danger"
            type="button"
            :disabled="saving"
            @click="removeProject(openProject)"
          >
            Quitar proyecto
          </button>
        </div>
      </section>
    </template>
  </div>
</template>
