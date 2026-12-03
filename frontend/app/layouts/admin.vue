<script setup lang="ts">
import { adminFetch, useAdminSession } from '~/composables/useAdminApi'

const open = ref(false)
const query = ref('')
const route = useRoute()
const { user } = useAdminSession()
const toast = useState('admin-toast', () => '')
const newLeads = ref(0)

const siteRoots = [
  '/admin/ajustes',
  '/admin/portafolio',
  '/admin/servicios',
  '/admin/equipo',
  '/admin/testimonios',
  '/admin/preguntas',
  '/admin/enlaces',
  '/admin/medios',
  '/admin/sitio',
]

interface NavItem {
  to: string
  label: string
  group: string
  keywords: string
  icon: 'home' | 'inbox' | 'agenda' | 'money' | 'site' | 'users'
}

const catalog: NavItem[] = [
  {
    to: '/admin',
    label: 'Inicio',
    group: 'Operación',
    keywords: 'dashboard resumen',
    icon: 'home',
  },
  {
    to: '/admin/leads',
    label: 'Mensajes',
    group: 'Operación',
    keywords: 'leads contacto clientes',
    icon: 'inbox',
  },
  {
    to: '/admin/agenda',
    label: 'Agenda',
    group: 'Operación',
    keywords: 'pendientes artistas tareas fechas calendario',
    icon: 'agenda',
  },
  {
    to: '/admin/finanzas',
    label: 'Finanzas',
    group: 'Operación',
    keywords: 'reparto ahorro isr ingresos gastos proyectos dinero',
    icon: 'money',
  },
  {
    to: '/admin/ajustes',
    label: 'Página web',
    group: 'Sitio',
    keywords: 'textos pistas imágenes servicios equipo testimonios preguntas enlaces medios',
    icon: 'site',
  },
  {
    to: '/admin/usuarios',
    label: 'Cuentas',
    group: 'Estudio',
    keywords: 'usuarios accesos',
    icon: 'users',
  },
]

const items = computed(() => {
  const needle = query.value.trim().toLowerCase()
  return catalog.filter((item) => {
    if (item.to === '/admin/usuarios' && user.value?.role !== 'superadmin') return false
    if (!needle) return true
    return `${item.label} ${item.keywords}`.toLowerCase().includes(needle)
  })
})

const groups = computed(() => [...new Set(items.value.map((item) => item.group))])

const inSite = computed(() => siteRoots.some((root) => route.path.startsWith(root)))
const isDetail = computed(() => route.path.split('/').filter(Boolean).length >= 3)

const here = computed(() => {
  if (route.path.startsWith('/admin/usuarios')) return 'Cuentas'
  if (route.path.startsWith('/admin/leads')) return 'Mensajes'
  if (route.path.startsWith('/admin/agenda')) return 'Agenda'
  if (route.path.startsWith('/admin/finanzas')) return 'Finanzas'
  if (inSite.value) return 'Página web'
  return 'Inicio'
})

const initials = computed(() =>
  (user.value?.full_name ?? 'CS')
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? '')
    .join('')
    .toUpperCase(),
)

function active(item: NavItem) {
  if (item.to === '/admin') return route.path === '/admin'
  if (item.label === 'Página web') return inSite.value
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

function groupItems(group: string) {
  return items.value.filter((item) => item.group === group)
}

watch(toast, (message) => {
  if (!import.meta.client || !message) return
  const current = message
  window.setTimeout(() => {
    if (toast.value === current) toast.value = ''
  }, 3200)
})

watch(
  () => route.path,
  () => {
    open.value = false
  },
)

onMounted(() => {
  void adminFetch<{ total: number }>('/admin/leads', {
    query: { status: 'new', page_size: 1 },
  })
    .then((page) => {
      newLeads.value = page.total
    })
    .catch(() => undefined)
})

async function logout() {
  const token = document.cookie
    .split('; ')
    .find((item) => item.startsWith('csrf_token='))
    ?.slice('csrf_token='.length)
  await $fetch('/api/v1/auth/logout', {
    method: 'POST',
    credentials: 'include',
    headers: token ? { 'X-CSRF-Token': decodeURIComponent(token) } : {},
  }).catch(() => undefined)
  user.value = null
  await navigateTo('/admin/login')
}
</script>

<template>
  <div class="admin-shell">
    <button
      v-if="open"
      class="admin-backdrop"
      type="button"
      aria-label="Cerrar menú"
      @click="open = false"
    />
    <aside class="admin-nav" :class="{ 'is-open': open }">
      <nav>
        <p class="admin-mark">
          <img src="/brand/logo-cherries.png" alt="" width="36" height="32" />
          <span>Cherry</span>
        </p>
        <label class="admin-nav-search">
          <span class="sr-only">Buscar en el panel</span>
          <input v-model="query" type="search" placeholder="Buscar" />
        </label>
        <template v-for="group in groups" :key="group">
          <p class="admin-group">{{ group }}</p>
          <NuxtLink
            v-for="item in groupItems(group)"
            :key="item.to"
            :to="item.to"
            :class="{ 'is-active': active(item) }"
          >
            <span class="admin-nav-label">
              <svg v-if="item.icon === 'home'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="3" y="3" width="7" height="7" rx="1.5" />
                <rect x="14" y="3" width="7" height="7" rx="1.5" />
                <rect x="3" y="14" width="7" height="7" rx="1.5" />
                <rect x="14" y="14" width="7" height="7" rx="1.5" />
              </svg>
              <svg v-else-if="item.icon === 'inbox'" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M4 6h16v12H4z" />
                <path d="M4 13h4l2 2h4l2-2h4" />
              </svg>
              <svg v-else-if="item.icon === 'agenda'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="4" y="5" width="16" height="15" rx="2" />
                <path d="M8 3v4M16 3v4M4 10h16" />
              </svg>
              <svg v-else-if="item.icon === 'money'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="3" y="6" width="18" height="12" rx="2" />
                <path d="M3 10h18" />
              </svg>
              <svg v-else-if="item.icon === 'site'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <path d="M3 9h18" />
              </svg>
              <svg v-else viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="9" cy="8" r="3" />
                <path d="M3.5 19c.6-3 2.8-4.5 5.5-4.5S14 16 14.6 19" />
                <circle cx="17" cy="9" r="2.2" />
                <path d="M16 14.6c2.2.3 3.8 1.6 4.5 4.4" />
              </svg>
              {{ item.label }}
            </span>
            <span v-if="item.to === '/admin/leads' && newLeads" class="admin-badge">{{
              newLeads
            }}</span>
          </NuxtLink>
        </template>
        <div class="admin-user">
          <span class="admin-avatar">{{ initials }}</span>
          <span>
            <strong>{{ user?.full_name ?? 'Cherry Studios' }}</strong>
            <small>{{ user?.role === 'superadmin' ? 'Administración' : 'Estudio' }}</small>
          </span>
        </div>
        <button class="linkish" type="button" @click="logout">Cerrar sesión</button>
      </nav>
    </aside>
    <div class="admin-content">
      <header class="admin-top">
        <button class="admin-menu" type="button" @click="open = true">Menú</button>
        <p class="admin-brand">{{ here }}</p>
      </header>
      <main class="admin-main">
        <p v-if="toast" class="admin-toast" role="status">{{ toast }}</p>
        <header class="erp-head">
          <div>
            <p v-if="isDetail" class="admin-kicker">{{ here }}</p>
            <h1 v-else class="admin-title">{{ here }}</h1>
          </div>
          <NuxtLink v-if="inSite" class="erp-ghost" to="/" target="_blank">Ver el sitio</NuxtLink>
        </header>
        <AdminSiteTabs v-if="inSite" />
        <slot />
      </main>
    </div>
  </div>
</template>
