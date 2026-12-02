<script setup lang="ts">
import { adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })
interface MediaItem {
  id: string
  original_filename: string
  status: string
  alt_text: string | null
  preview_url: string | null
  kind: string
}
const kind = ref('')
const statusLabel: Record<string, string> = {
  uploaded: 'En cola',
  processing: 'Procesando',
  ready: 'Listo',
  failed: 'Falló',
}
const items = ref<MediaItem[]>([])

async function load() {
  const page = await adminFetch<{ items: MediaItem[] }>('/admin/media', {
    query: { kind: kind.value || undefined, page_size: 40 },
  })
  items.value = page.items
}

function showKind(next: string) {
  kind.value = next
  void load()
}
await load()
</script>

<template>
  <div>
    <div class="erp-toolbar">
      <div class="admin-tabs" role="group" aria-label="Filtrar archivos">
        <button class="admin-chip" type="button" :aria-pressed="kind === ''" @click="showKind('')">
          Todo
        </button>
        <button
          class="admin-chip"
          type="button"
          :aria-pressed="kind === 'image'"
          @click="showKind('image')"
        >
          Imágenes
        </button>
        <button
          class="admin-chip"
          type="button"
          :aria-pressed="kind === 'audio'"
          @click="showKind('audio')"
        >
          Audio
        </button>
      </div>
    </div>
    <p v-if="!items.length" class="admin-empty">No hay archivos con ese filtro.</p>
    <div v-else class="erp-table-wrap">
      <table class="erp-table">
        <thead>
          <tr>
            <th>Archivo</th>
            <th>Tipo</th>
            <th>Estado</th>
            <th>Texto alternativo</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>
              <span class="erp-person">
                <img
                  v-if="item.preview_url && item.kind === 'image'"
                  class="erp-thumb"
                  :src="item.preview_url"
                  alt=""
                  width="40"
                  height="40"
                />
                <span v-else class="admin-avatar">{{ item.kind === 'audio' ? '♪' : 'IMG' }}</span>
                <strong>{{ item.original_filename }}</strong>
              </span>
            </td>
            <td class="erp-muted">{{ item.kind === 'audio' ? 'Audio' : 'Imagen' }}</td>
            <td>
              <span class="erp-status" :data-status="item.status">{{
                statusLabel[item.status] ?? item.status
              }}</span>
            </td>
            <td class="erp-muted">{{ item.alt_text ?? 'Sin texto alternativo' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
