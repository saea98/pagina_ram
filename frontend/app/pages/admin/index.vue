<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

type PartnerKey = 'chemita' | 'ramzy'
type Status = 'pending' | 'in_progress' | 'waiting' | 'done' | 'cancelled'
type Priority = 'high' | 'medium' | 'low'

interface Project {
  id: string
  name: string
  client_name: string | null
  income_cents: number
  after_iva_cents: number
  expense_cents: number
  profit_cents: number
  entries: { id: string }[]
}

interface Side {
  collected_cents: number
  after_iva_cents: number
  isr_cents: number
  net_cents: number
}

interface FinanceMonth {
  month: string
  partners: { key: PartnerKey; name: string }[]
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

interface AgendaItem {
  id: string
  artist_name: string
  title: string
  due_on: string | null
  priority: Priority
  status: Status
  overdue: boolean
}

interface AgendaList {
  items: AgendaItem[]
}

interface Stats {
  top_pieces: { title: string; plays: number }[]
}

const priorityLabels: Record<Priority, string> = {
  high: 'Alta',
  medium: 'Media',
  low: 'Baja',
}
const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const toast = useState('admin-toast', () => '')

function mexicoToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(new Date())
}

const month = ref(mexicoToday().slice(0, 7))
const finance = ref<FinanceMonth | null>(null)
const agenda = ref<AgendaList | null>(null)
const pieces = ref<Stats['top_pieces']>([])
const financeError = ref('')
const agendaError = ref('')

const earned = computed(() => finance.value?.projects.filter((item) => item.entries.length) ?? [])
const openTasks = computed(() => agenda.value?.items ?? [])
const overdueCount = computed(() => openTasks.value.filter((item) => item.overdue).length)

function money(cents: number) {
  return pesos.format(cents / 100)
}

function monthLabel(value: string) {
  const label = new Intl.DateTimeFormat('es-MX', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(`${value}-01T00:00:00Z`))
  return label.charAt(0).toUpperCase() + label.slice(1)
}

function when(iso: string) {
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  }).format(new Date(`${iso}T00:00:00Z`))
}

async function loadFinance() {
  financeError.value = ''
  try {
    finance.value = await adminFetch<FinanceMonth>('/admin/finance', {
      query: { month: month.value },
    })
  } catch (error) {
    financeError.value = adminErrorMessage(error)
  }
}

async function loadAgenda() {
  agendaError.value = ''
  try {
    agenda.value = await adminFetch<AgendaList>('/admin/agenda', {
      query: { status: 'open' },
    })
  } catch (error) {
    agendaError.value = adminErrorMessage(error)
  }
}

async function loadPieces() {
  try {
    const stats = await adminFetch<Stats>('/admin/stats/overview')
    pieces.value = stats.top_pieces
  } catch {
    pieces.value = []
  }
}

async function toggleDone(item: AgendaItem) {
  try {
    await adminFetch(`/admin/agenda/${item.id}`, {
      method: 'PATCH',
      body: { status: item.status === 'done' ? 'pending' : 'done' },
    })
    await loadAgenda()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

watch(month, () => {
  void loadFinance()
})

await Promise.all([loadFinance(), loadAgenda(), loadPieces()])
</script>

<template>
  <div>
    <div class="erp-toolbar finance-toolbar">
      <label class="admin-field">
        <span>Mes</span>
        <input v-model="month" type="month" />
      </label>
    </div>

    <p v-if="financeError" class="admin-error">{{ financeError }}</p>

    <section v-if="finance" class="admin-stats">
      <article class="admin-stat">
        <span>Cobrado</span>
        <b>{{ money(finance.settlement.income_cents) }}</b>
        <small v-if="finance.settlement.income_cents">
          Queda {{ money(finance.settlement.after_iva_cents) }} sin el IVA
        </small>
      </article>
      <article class="admin-stat">
        <span>Gastos</span>
        <b>{{ money(finance.settlement.expense_cents) }}</b>
      </article>
      <article class="admin-stat">
        <span>Ganancia</span>
        <b :class="{ 'is-loss': finance.settlement.profit_cents < 0 }">
          {{ money(finance.settlement.profit_cents) }}
        </b>
      </article>
      <article class="admin-stat">
        <span>Ahorro 10 %</span>
        <b>{{ money(finance.settlement.savings_cents) }}</b>
      </article>
    </section>

    <div class="dash-grid">
      <section>
        <div class="dash-head">
          <h2>Lo ganado en {{ monthLabel(month) }}</h2>
          <NuxtLink class="erp-ghost" to="/admin/finanzas">Ver finanzas</NuxtLink>
        </div>
        <p v-if="finance && !earned.length" class="admin-hint">
          Este mes todavía no hay movimientos.
        </p>
        <div v-else-if="earned.length" class="erp-table-wrap">
          <table class="erp-table">
            <thead>
              <tr>
                <th>Proyecto</th>
                <th>Ingresos</th>
                <th>Queda sin IVA</th>
                <th>Gastos</th>
                <th>Ganancia</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="project in earned" :key="project.id">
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
              </tr>
            </tbody>
          </table>
        </div>

        <template v-if="finance">
          <div class="dash-head dash-split">
            <h2>Lo que queda</h2>
          </div>
          <div class="erp-table-wrap">
            <table class="erp-table">
              <thead>
                <tr>
                  <th>Quién</th>
                  <th>Cobrado</th>
                  <th>Queda sin IVA</th>
                  <th>Su parte del ISR</th>
                  <th>Le queda</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="partner in finance.partners" :key="partner.key">
                  <td>
                    <strong>{{ partner.name }}</strong>
                  </td>
                  <td>{{ money(finance.settlement.sides[partner.key].collected_cents) }}</td>
                  <td>{{ money(finance.settlement.sides[partner.key].after_iva_cents) }}</td>
                  <td>{{ money(finance.settlement.sides[partner.key].isr_cents) }}</td>
                  <td :class="{ 'is-loss': finance.settlement.sides[partner.key].net_cents < 0 }">
                    {{ money(finance.settlement.sides[partner.key].net_cents) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="finance-transfer">{{ finance.settlement.summary }}</p>
          <p v-for="warning in finance.settlement.warnings" :key="warning" class="admin-error">
            {{ warning }}
          </p>
        </template>
      </section>

      <section>
        <div class="dash-head">
          <h2>
            Pendientes
            <span v-if="agenda" class="erp-muted">
              {{ openTasks.length }}
              <template v-if="overdueCount"> · {{ overdueCount }} vencidos</template>
            </span>
          </h2>
          <NuxtLink class="erp-ghost" to="/admin/agenda">Ver la agenda</NuxtLink>
        </div>
        <p v-if="agendaError" class="admin-error">{{ agendaError }}</p>
        <p v-else-if="agenda && !openTasks.length" class="admin-hint">
          No hay pendientes abiertos.
        </p>
        <div v-else-if="openTasks.length" class="erp-table-wrap">
          <table class="erp-table dash-tasks">
            <thead>
              <tr>
                <th></th>
                <th>Artista</th>
                <th>Pendiente</th>
                <th>Fecha</th>
                <th>Prioridad</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in openTasks" :key="item.id">
                <td>
                  <input
                    class="agenda-check"
                    type="checkbox"
                    :checked="item.status === 'done'"
                    :aria-label="`Marcar “${item.title}” como hecho`"
                    @change="toggleDone(item)"
                  />
                </td>
                <td>{{ item.artist_name }}</td>
                <td>{{ item.title }}</td>
                <td :class="{ 'is-loss': item.overdue }">
                  {{ item.due_on ? when(item.due_on) : 'Sin fecha' }}
                  <div v-if="item.overdue" class="erp-muted">Vencido</div>
                </td>
                <td>
                  <span class="erp-status" :data-status="item.priority">
                    {{ priorityLabels[item.priority] }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>

    <template v-if="pieces.length">
      <h2 class="dash-plays">Piezas más escuchadas</h2>
      <p v-for="piece in pieces" :key="piece.title">{{ piece.title }} · {{ piece.plays }}</p>
    </template>
  </div>
</template>
