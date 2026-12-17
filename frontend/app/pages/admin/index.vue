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
const priorityOptions = (Object.keys(priorityLabels) as Priority[]).map((value) => ({
  value,
  label: priorityLabels[value],
}))
const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const toast = useState('admin-toast', () => '')

function mexicoToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(new Date())
}

const month = ref(mexicoToday().slice(0, 7))
const shownMonth = ref(month.value)
const finance = ref<FinanceMonth | null>(null)
const agenda = ref<AgendaList | null>(null)
const pieces = ref<Stats['top_pieces']>([])
const financeError = ref('')
const agendaError = ref('')

const earned = computed(() => finance.value?.projects.filter((item) => item.entries.length) ?? [])
const openTasks = computed(() => agenda.value?.items ?? [])
const overdueCount = computed(() => openTasks.value.filter((item) => item.overdue).length)
const chartMax = computed(() => Math.max(...earned.value.map((item) => item.income_cents), 1))

function barHeight(cents: number) {
  if (cents <= 0) return '6%'
  return `${Math.max(10, Math.round((cents / chartMax.value) * 100))}%`
}

function shortName(name: string) {
  return name.length > 8 ? `${name.slice(0, 7)}…` : name
}

function money(cents: number) {
  return pesos.format(cents / 100)
}

function isMonth(value: string) {
  return /^\d{4}-(0[1-9]|1[0-2])$/.test(value)
}

function monthLabel(value: string) {
  const source = isMonth(value) ? value : shownMonth.value
  const date = new Date(`${source}-01T00:00:00Z`)
  if (Number.isNaN(date.getTime())) return source
  const label = new Intl.DateTimeFormat('es-MX', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date)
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
  if (!isMonth(month.value)) return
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

async function saveTask(
  item: AgendaItem,
  field: 'artist_name' | 'title' | 'due_on' | 'priority',
  value: string,
) {
  const body: Record<string, string | null> = {}
  if (field === 'artist_name' || field === 'title') {
    if (!value.trim()) {
      toast.value = field === 'title' ? 'Escribe el pendiente.' : 'Escribe el artista.'
      return
    }
    body[field] = value.trim()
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
    await loadAgenda()
  } catch (error) {
    toast.value = adminErrorMessage(error)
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

watch(month, (value) => {
  if (!isMonth(value)) return
  shownMonth.value = value
  void loadFinance()
})

await Promise.all([loadFinance(), loadAgenda(), loadPieces()])
</script>

<template>
  <div>
    <p v-if="financeError && !finance" class="admin-error admin-phone-only">{{ financeError }}</p>
    <div v-if="finance" class="admin-phone-only">
      <label class="phone-search">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="11" cy="11" r="6.5" />
          <path d="M16 16.5L20 20.5" />
        </svg>
        <input v-model="month" type="month" aria-label="Mes" />
      </label>

      <p v-if="financeError" class="admin-error">{{ financeError }}</p>

      <section class="phone-kpis">
        <article>
          <span class="phone-ico" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <circle cx="9" cy="8" r="3" />
              <path d="M3.5 19c.6-3 2.8-4.5 5.5-4.5S14 16 14.6 19" />
              <circle cx="17" cy="9" r="2.2" />
            </svg>
          </span>
          <b>{{ money(finance.settlement.income_cents) }}</b>
          <span>Cobrado</span>
          <small v-if="finance.settlement.income_cents">
            Queda {{ money(finance.settlement.after_iva_cents) }}
          </small>
        </article>
        <article>
          <span class="phone-ico" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M4 7h16l-1.2 11H5.2L4 7z" />
              <path d="M8 7V5.5A2.5 2.5 0 0 1 10.5 3h3A2.5 2.5 0 0 1 16 5.5V7" />
            </svg>
          </span>
          <b>{{ money(finance.settlement.expense_cents) }}</b>
          <span>Gastos</span>
        </article>
        <article>
          <span class="phone-ico" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M3 16l5-5 3.5 3.5L20 6" />
              <path d="M14 6h6v6" />
            </svg>
          </span>
          <b :class="{ 'is-loss': finance.settlement.profit_cents < 0 }">
            {{ money(finance.settlement.profit_cents) }}
          </b>
          <span>Ganancia</span>
        </article>
        <article>
          <span class="phone-ico" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M12 3v18" />
              <path
                d="M7 8.5c0-2 2-3.5 5-3.5s5 1.4 5 3.4-2 3.2-5 3.6-5 1.6-5 3.6 2.2 3.4 5 3.4 5-1.5 5-3.5"
              />
            </svg>
          </span>
          <b>{{ money(finance.settlement.savings_cents) }}</b>
          <span>Ahorro 10%</span>
        </article>
      </section>

      <section class="phone-card">
        <div class="phone-card-head">
          <h2>Resumen</h2>
          <span class="phone-pill">{{ monthLabel(shownMonth) }}</span>
        </div>
        <p v-if="!earned.length" class="admin-hint">Este mes todavía no hay movimientos.</p>
        <div
          v-else
          class="phone-chart"
          role="img"
          :aria-label="`Ingresos por proyecto en ${monthLabel(shownMonth)}`"
        >
          <div class="phone-axis" aria-hidden="true">
            <span>{{ money(chartMax) }}</span>
            <span>{{ money(Math.round(chartMax / 2)) }}</span>
            <span>{{ money(0) }}</span>
          </div>
          <div class="phone-bars">
            <div v-for="project in earned" :key="project.id" class="phone-bar">
              <span class="phone-track">
                <i :style="{ height: barHeight(project.income_cents) }" />
              </span>
              <span>{{ shortName(project.name) }}</span>
            </div>
          </div>
        </div>
      </section>

      <section class="phone-card">
        <div class="phone-card-head">
          <h2>Lo que queda</h2>
          <NuxtLink to="/admin/finanzas">Ver</NuxtLink>
        </div>
        <article v-for="partner in finance.partners" :key="partner.key" class="phone-row">
          <span>
            <strong>{{ partner.name }}</strong>
            <small>
              Cobrado {{ money(finance.settlement.sides[partner.key].collected_cents) }}
            </small>
          </span>
          <b :class="{ 'is-loss': finance.settlement.sides[partner.key].net_cents < 0 }">
            {{ money(finance.settlement.sides[partner.key].net_cents) }}
          </b>
        </article>
        <p class="phone-note">{{ finance.settlement.summary }}</p>
      </section>

      <section class="phone-card">
        <div class="phone-card-head">
          <h2>
            Pendientes
            <span v-if="agenda" class="phone-count">{{ openTasks.length }}</span>
          </h2>
          <NuxtLink to="/admin/agenda">Ver</NuxtLink>
        </div>
        <p v-if="agendaError" class="admin-error">{{ agendaError }}</p>
        <p v-else-if="agenda && !openTasks.length" class="admin-hint">
          No hay pendientes abiertos.
        </p>
        <article v-for="item in openTasks" :key="item.id" class="phone-row">
          <input
            class="agenda-check"
            type="checkbox"
            :checked="item.status === 'done'"
            :aria-label="`Marcar “${item.title}” como hecho`"
            @change="toggleDone(item)"
          />
          <span>
            <AdminInlineEdit
              :text="item.title"
              label="pendiente"
              @save="saveTask(item, 'title', $event)"
            >
              <strong>{{ item.title }}</strong>
            </AdminInlineEdit>
            <small>
              <AdminInlineEdit
                :text="item.artist_name"
                label="artista"
                @save="saveTask(item, 'artist_name', $event)"
              />
              ·
              <AdminInlineEdit
                :text="item.due_on ?? ''"
                label="fecha"
                type="date"
                @save="saveTask(item, 'due_on', $event)"
              >
                {{ item.due_on ? when(item.due_on) : 'Sin fecha' }}
              </AdminInlineEdit>
            </small>
          </span>
          <em :class="{ 'is-loss': item.overdue }">
            <AdminInlineEdit
              :text="item.priority"
              label="prioridad"
              :options="priorityOptions"
              @save="saveTask(item, 'priority', $event)"
            >
              {{ priorityLabels[item.priority] }}
            </AdminInlineEdit>
          </em>
        </article>
      </section>
    </div>

    <div class="admin-desk-only">
      <div class="erp-toolbar finance-toolbar">
        <label class="admin-field">
          <span>Mes</span>
          <input v-model="month" type="month" />
        </label>
      </div>

      <p v-if="financeError" class="admin-error">{{ financeError }}</p>

      <section v-if="finance" class="admin-stats dash-kpis">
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
            <h2>Lo ganado en {{ monthLabel(shownMonth) }}</h2>
            <NuxtLink class="erp-primary" to="/admin/finanzas">Ver finanzas</NuxtLink>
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
                    <div v-if="project.client_name" class="erp-muted">
                      {{ project.client_name }}
                    </div>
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
            <NuxtLink class="erp-primary" to="/admin/agenda">Ver la agenda</NuxtLink>
          </div>
          <p class="finance-note">Doble clic en un dato del pendiente para cambiarlo.</p>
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
                  <td>
                    <AdminInlineEdit
                      :text="item.artist_name"
                      label="artista"
                      @save="saveTask(item, 'artist_name', $event)"
                    />
                  </td>
                  <td>
                    <AdminInlineEdit
                      :text="item.title"
                      label="pendiente"
                      @save="saveTask(item, 'title', $event)"
                    />
                  </td>
                  <td :class="{ 'is-loss': item.overdue }">
                    <AdminInlineEdit
                      :text="item.due_on ?? ''"
                      label="fecha"
                      type="date"
                      @save="saveTask(item, 'due_on', $event)"
                    >
                      {{ item.due_on ? when(item.due_on) : 'Sin fecha' }}
                    </AdminInlineEdit>
                    <div v-if="item.overdue" class="erp-muted">Vencido</div>
                  </td>
                  <td>
                    <AdminInlineEdit
                      :text="item.priority"
                      label="prioridad"
                      :options="priorityOptions"
                      @save="saveTask(item, 'priority', $event)"
                    >
                      <span class="erp-status" :data-status="item.priority">
                        {{ priorityLabels[item.priority] }}
                      </span>
                    </AdminInlineEdit>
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
  </div>
</template>
