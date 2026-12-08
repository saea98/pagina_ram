<script setup lang="ts">
import type { Site } from '~/types/public'

const { data: site } = await usePublic<Site>('/public/site', 'site')
const route = useRoute()
const sheet = computed(() => ['/aviso-de-privacidad', '/nosotros'].includes(route.path))
</script>

<template>
  <div>
    <a class="skip-link" href="#contenido">Saltar al contenido</a>
    <SiteSplash />
    <SiteHeader :site="site" />
    <SiteProgressRail v-if="!sheet" />
    <div id="contenido" class="site-clip" tabindex="-1">
      <slot />
      <SiteFooter :site="site" />
    </div>
    <SiteWhatsAppFloat v-if="site" :site="site" variant="corner" />
    <SiteWhatsAppFloat v-if="site" :site="site" />
    <ClientOnly>
      <PlayerGlobalPlayer />
    </ClientOnly>
  </div>
</template>
