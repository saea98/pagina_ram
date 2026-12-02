<script setup lang="ts">
const route = useRoute()

const tabs = [
  ['/admin/ajustes', 'Textos'],
  ['/admin/portafolio', 'Pistas'],
  ['/admin/servicios', 'Servicios'],
  ['/admin/equipo', 'Equipo'],
  ['/admin/testimonios', 'Testimonios'],
  ['/admin/preguntas', 'Preguntas'],
  ['/admin/enlaces', 'Enlaces'],
  ['/admin/medios', 'Imágenes'],
] as const

function current(path: string) {
  return route.path === path || route.path.startsWith(`${path}/`)
}
</script>

<template>
  <nav class="site-tabs" aria-label="Edición de la página">
    <NuxtLink
      v-for="[to, label] in tabs"
      :key="to"
      :to="to"
      :aria-current="current(to) ? 'page' : undefined"
    >
      {{ label }}
    </NuxtLink>
  </nav>
</template>
