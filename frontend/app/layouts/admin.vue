<script setup lang="ts">
import { useAdminSession } from '~/composables/useAdminApi'

const open = ref(false)
const query = ref('')
const route = useRoute()
const { user } = useAdminSession()
const toast = useState('admin-toast', () => '')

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
  icon: 'home' | 'agenda' | 'money' | 'site' | 'users' | 'prices' | 'quote' | 'stock'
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
    to: '/admin/precios',
    label: 'Precios',
    group: 'Operación',
    keywords: 'lista servicios productos inflación tarifas',
    icon: 'prices',
  },
  {
    to: '/admin/cotizaciones',
    label: 'Cotizaciones',
    group: 'Operación',
    keywords: 'cotizar clientes pdf presupuesto',
    icon: 'quote',
  },
  {
    to: '/admin/almacen',
    label: 'Almacén',
    group: 'Operación',
    keywords: 'inventario estudio equipo cosas stock',
    icon: 'stock',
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

const tabs = computed(() =>
  catalog.filter((item) => item.to !== '/admin/usuarios' || user.value?.role === 'superadmin'),
)

function tabLabel(item: NavItem) {
  if (item.to === '/admin/ajustes') return 'Página'
  if (item.to === '/admin/cotizaciones') return 'Cotiza'
  return item.label
}

const groups = computed(() => [...new Set(items.value.map((item) => item.group))])

const inSite = computed(() => siteRoots.some((root) => route.path.startsWith(root)))
const isDetail = computed(() => route.path.split('/').filter(Boolean).length >= 3)

const here = computed(() => {
  if (route.path.startsWith('/admin/usuarios')) return 'Cuentas'
  if (route.path.startsWith('/admin/agenda')) return 'Agenda'
  if (route.path.startsWith('/admin/finanzas')) return 'Finanzas'
  if (route.path.startsWith('/admin/precios')) return 'Precios'
  if (route.path.startsWith('/admin/cotizaciones')) return 'Cotizaciones'
  if (route.path.startsWith('/admin/almacen')) return 'Almacén'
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
    <a class="skip-link" href="#panel">Saltar al contenido</a>
    <button
      v-if="open"
      class="admin-backdrop"
      type="button"
      aria-label="Cerrar menú"
      @click="open = false"
    />
    <aside id="admin-nav" class="admin-nav" :class="{ 'is-open': open }">
      <nav>
        <p class="admin-mark">
          <img src="/brand/logo-cherries-crudo.png" alt="" width="42" height="36" />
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
              <svg v-else-if="item.icon === 'agenda'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="4" y="5" width="16" height="15" rx="2" />
                <path d="M8 3v4M16 3v4M4 10h16" />
              </svg>
              <svg v-else-if="item.icon === 'money'" viewBox="0 0 24 24" aria-hidden="true">
                <rect x="3" y="6" width="18" height="12" rx="2" />
                <path d="M3 10h18" />
              </svg>
              <svg v-else-if="item.icon === 'prices'" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M7 7h10v10H7z" />
                <path d="M9 11h6M9 14h4" />
              </svg>
              <svg v-else-if="item.icon === 'quote'" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M6 4h9l3 3v13H6z" />
                <path d="M15 4v4h4M8 12h8M8 16h5" />
              </svg>
              <svg v-else-if="item.icon === 'stock'" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M3 8l9-4 9 4-9 4-9-4z" />
                <path d="M3 8v8l9 4 9-4V8" />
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
        <p class="admin-phone-brand">
          <img src="/brand/logo-cherries-crudo.png" alt="" width="28" height="24" />
          <span>Cherry</span>
        </p>
        <button
          class="admin-menu"
          type="button"
          :aria-expanded="open"
          aria-controls="admin-nav"
          @click="open = true"
        >
          Menú
        </button>
        <p class="admin-brand">{{ here }}</p>
        <button class="admin-phone-out" type="button" @click="logout">Salir</button>
      </header>
      <main id="panel" class="admin-main" tabindex="-1">
        <p v-if="toast" class="admin-toast" role="status" aria-live="polite">{{ toast }}</p>
        <header class="erp-head" :class="{ 'is-home': route.path === '/admin' }">
          <div>
            <p v-if="isDetail" class="admin-kicker">{{ here }}</p>
            <h1 v-else class="admin-title">{{ here }}</h1>
          </div>
          <div class="erp-head-actions">
            <NuxtLink v-if="inSite" class="erp-ghost" to="/" target="_blank">Ver el sitio</NuxtLink>
            <div id="admin-head-actions" />
          </div>
        </header>
        <AdminSiteTabs v-if="inSite" />
        <slot />
      </main>
    </div>
    <nav class="admin-tabbar" aria-label="Secciones">
      <NuxtLink
        v-for="item in tabs"
        :key="item.to"
        :to="item.to"
        :class="{ 'is-active': active(item) }"
      >
        <svg v-if="item.icon === 'home'" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="3" y="3" width="7" height="7" rx="1.5" />
          <rect x="14" y="3" width="7" height="7" rx="1.5" />
          <rect x="3" y="14" width="7" height="7" rx="1.5" />
          <rect x="14" y="14" width="7" height="7" rx="1.5" />
        </svg>
        <svg v-else-if="item.icon === 'agenda'" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="4" y="5" width="16" height="15" rx="2" />
          <path d="M8 3v4M16 3v4M4 10h16" />
        </svg>
        <svg v-else-if="item.icon === 'money'" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="3" y="6" width="18" height="12" rx="2" />
          <path d="M3 10h18" />
        </svg>
        <svg v-else-if="item.icon === 'prices'" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M7 7h10v10H7z" />
          <path d="M9 11h6M9 14h4" />
        </svg>
        <svg v-else-if="item.icon === 'quote'" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M6 4h9l3 3v13H6z" />
          <path d="M15 4v4h4M8 12h8M8 16h5" />
        </svg>
        <svg v-else-if="item.icon === 'stock'" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M3 8l9-4 9 4-9 4-9-4z" />
          <path d="M3 8v8l9 4 9-4V8" />
        </svg>
        <svg v-else-if="item.icon === 'site'" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M4 7h16l-1.2 11H5.2L4 7z" />
          <path d="M8 7V5.5A2.5 2.5 0 0 1 10.5 3h3A2.5 2.5 0 0 1 16 5.5V7" />
        </svg>
        <svg v-else viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="8" r="3.2" />
          <path d="M5 19.5c.8-3.2 3.2-4.8 7-4.8s6.2 1.6 7 4.8" />
        </svg>
        <span>{{ tabLabel(item) }}</span>
      </NuxtLink>
    </nav>
  </div>
</template>
