<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

interface StockItem {
  id: string
  name: string
  quantity: number
  notes: string | null
}

const toast = useState('admin-toast', () => '')
const items = ref<StockItem[]>([])
const loadError = ref('')
const formError = ref('')
const saving = ref(false)
const editingId = ref('')
const form = reactive({ name: '', quantity: '1', notes: '' })

const editing = computed(() => items.value.find((item) => item.id === editingId.value))

async function load() {
  loadError.value = ''
  try {
    items.value = await adminFetch<StockItem[]>('/admin/stock')
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

function startEdit(item: StockItem) {
  editingId.value = item.id
  form.name = item.name
  form.quantity = String(item.quantity)
  form.notes = item.notes ?? ''
  formError.value = ''
}

function resetForm() {
  editingId.value = ''
  form.name = ''
  form.quantity = '1'
  form.notes = ''
  formError.value = ''
}

async function save() {
  const quantity = Number(form.quantity)
  if (!form.name.trim() || !Number.isInteger(quantity) || quantity < 0) {
    formError.value = 'Escribe el nombre y una cantidad entera.'
    return
  }
  saving.value = true
  formError.value = ''
  const body = { name: form.name.trim(), quantity, notes: form.notes.trim() || null }
  try {
    if (editing.value) {
      await adminFetch(`/admin/stock/${editing.value.id}`, { method: 'PATCH', body })
      toast.value = 'Artículo actualizado.'
    } else {
      await adminFetch('/admin/stock', { method: 'POST', body })
      toast.value = 'Artículo agregado.'
    }
    resetForm()
    await load()
  } catch (error) {
    formError.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function saveCell(item: StockItem, field: 'name' | 'quantity' | 'notes', value: string) {
  const body: { name?: string; quantity?: number; notes?: string | null } = {}
  if (field === 'name') {
    if (!value.trim()) {
      toast.value = 'El artículo necesita un nombre.'
      return
    }
    body.name = value.trim()
  } else if (field === 'notes') {
    body.notes = value.trim() || null
  } else {
    const quantity = Number(value)
    if (!Number.isInteger(quantity) || quantity < 0) {
      toast.value = 'La cantidad tiene que ser un entero.'
      return
    }
    body.quantity = quantity
  }
  try {
    await adminFetch(`/admin/stock/${item.id}`, { method: 'PATCH', body })
    toast.value = 'Dato actualizado.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

async function remove(item: StockItem) {
  if (!confirm(`¿Quitar “${item.name}” del almacén?`)) return
  try {
    await adminFetch(`/admin/stock/${item.id}`, { method: 'DELETE' })
    if (editingId.value === item.id) resetForm()
    toast.value = 'Artículo quitado del almacén.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

await load()
</script>

<template>
  <div>
    <p class="finance-note">
      Lo que hay en el estudio. La cantidad es la que queda a la mano. Doble clic en un dato para
      cambiarlo.
    </p>
    <p v-if="loadError" class="admin-error">{{ loadError }}</p>
    <div v-else-if="items.length" class="erp-table-wrap">
      <table class="erp-table">
        <thead>
          <tr>
            <th>Artículo</th>
            <th>Cantidad</th>
            <th>Notas</th>
            <th><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>
              <AdminInlineEdit
                :text="item.name"
                label="artículo"
                @save="saveCell(item, 'name', $event)"
              >
                <strong>{{ item.name }}</strong>
              </AdminInlineEdit>
            </td>
            <td>
              <AdminInlineEdit
                :text="String(item.quantity)"
                label="cantidad"
                inputmode="numeric"
                @save="saveCell(item, 'quantity', $event)"
              />
            </td>
            <td>
              <AdminInlineEdit
                :text="item.notes ?? ''"
                label="notas"
                @save="saveCell(item, 'notes', $event)"
              >
                <span class="erp-muted">{{ item.notes || '—' }}</span>
              </AdminInlineEdit>
            </td>
            <td>
              <div class="erp-order">
                <button class="erp-icon" type="button" @click="startEdit(item)">Editar</button>
                <button class="erp-icon" type="button" @click="remove(item)">Quitar</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="admin-hint">Todavía no hay nada en el almacén.</p>

    <form class="account-edit" @submit.prevent="save">
      <h2>{{ editing ? `Editar ${editing.name}` : 'Agregar al almacén' }}</h2>
      <label class="admin-field">
        <span>Nombre</span>
        <input v-model="form.name" required />
      </label>
      <label class="admin-field">
        <span>Cantidad</span>
        <input v-model="form.quantity" type="number" min="0" step="1" required />
      </label>
      <label class="admin-field">
        <span>Notas</span>
        <input v-model="form.notes" />
      </label>
      <p v-if="formError" class="admin-error">{{ formError }}</p>
      <div class="finance-actions">
        <button class="erp-primary" type="submit" :disabled="saving">
          {{ editing ? 'Guardar' : 'Agregar' }}
        </button>
        <button v-if="editing" class="erp-ghost" type="button" @click="resetForm">Cancelar</button>
      </div>
    </form>
  </div>
</template>
