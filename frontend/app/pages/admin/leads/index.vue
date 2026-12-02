<script setup lang="ts">
import { adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

interface LeadCard {
  id: string
  name: string
  service_title: string | null
  utm_source: string | null
  status: string
  created_at: string
}

const status = ref('')
const q = ref('')
const items = ref<LeadCard[]>([])
const labels: Record<string, string> = {
  new: 'Nuevo',
  contacted: 'Contactado',
  quoted: 'Cotizado',
  won: 'Ganado',
  lost: 'Perdido',
}
async function load() {
  const page = await adminFetch<{ items: LeadCard[] }>('/admin/leads', {
    query: { status: status.value || undefined, q: q.value, page_size: 50 },
  })
  items.value = page.items
}

function showStatus(next: string) {
  status.value = next
  void load()
}

function when(iso: string) {
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(new Date(iso))
}

function initials(name: string) {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? '')
    .join('')
    .toUpperCase()
}

await load()

let searchTimer = 0
watch(q, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void load(), 250)
})
</script>

<template>
  <div>
    <div class="erp-toolbar">
      <input v-model="q" class="admin-search" type="search" placeholder="Buscar mensaje" />
      <div class="admin-tabs" role="group" aria-label="Filtrar por estado">
        <button
          class="admin-chip"
          type="button"
          :aria-pressed="status === ''"
          @click="showStatus('')"
        >
          Todos
        </button>
        <button
          v-for="(label, key) in labels"
          :key="key"
          class="admin-chip"
          type="button"
          :aria-pressed="status === key"
          @click="showStatus(String(key))"
        >
          {{ label }}
        </button>
      </div>
      <a class="erp-ghost" href="/api/v1/admin/leads/export.csv">Exportar</a>
    </div>

    <p v-if="!items.length" class="admin-empty">No hay mensajes con ese filtro.</p>
    <div v-else class="erp-table-wrap">
      <table class="erp-table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Fecha</th>
            <th>Servicio</th>
            <th>Origen</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="lead in items"
            :key="lead.id"
            class="is-link"
            @click="navigateTo(`/admin/leads/${lead.id}`)"
          >
            <td>
              <span class="erp-person">
                <span class="admin-avatar">{{ initials(lead.name) }}</span>
                <NuxtLink class="erp-name" :to="`/admin/leads/${lead.id}`" @click.stop>{{
                  lead.name
                }}</NuxtLink>
              </span>
            </td>
            <td class="erp-muted">{{ when(lead.created_at) }}</td>
            <td>{{ lead.service_title ?? 'Sin servicio' }}</td>
            <td class="erp-muted">{{ lead.utm_source ?? 'directo' }}</td>
            <td>
              <span class="erp-status" :data-status="lead.status">{{ labels[lead.status] }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
