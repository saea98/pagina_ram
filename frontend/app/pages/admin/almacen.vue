<script setup lang="ts">
import { adminErrorMessage, adminFetch } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })

interface StockCategory {
  id: string
  name: string
}
interface StockItem {
  id: string
  category_id: string
  name: string
  quantity: number
  notes: string | null
}

const toast = useState('admin-toast', () => '')
const categories = ref<StockCategory[]>([])
const items = ref<StockItem[]>([])
const loadError = ref('')
const formError = ref('')
const saving = ref(false)
const categoryOpen = ref(false)
const itemOpen = ref(false)
const editingCategoryId = ref('')
const editingItemId = ref('')
const categoryName = ref('')
const categoryField = ref<HTMLInputElement | null>(null)
const itemField = ref<HTMLInputElement | null>(null)
const draggingId = ref('')
const overCategoryId = ref('')
const form = reactive({ category_id: '', name: '', quantity: '1', notes: '' })

const editingCategory = computed(
  () => categories.value.find((item) => item.id === editingCategoryId.value) ?? null,
)
const editingItem = computed(
  () => items.value.find((item) => item.id === editingItemId.value) ?? null,
)
const draggingCategoryId = computed(
  () => items.value.find((item) => item.id === draggingId.value)?.category_id ?? '',
)
const groups = computed(() =>
  [...categories.value]
    .sort((a, b) => a.name.localeCompare(b.name, 'es'))
    .map((category) => ({
      ...category,
      items: items.value.filter((item) => item.category_id === category.id),
    })),
)

async function load() {
  loadError.value = ''
  try {
    const report = await adminFetch<{ categories: StockCategory[]; items: StockItem[] }>(
      '/admin/stock',
    )
    categories.value = report.categories
    items.value = report.items
  } catch (error) {
    loadError.value = adminErrorMessage(error)
  }
}

async function openCategory(category: StockCategory | null) {
  editingCategoryId.value = category?.id ?? ''
  categoryName.value = category?.name ?? ''
  formError.value = ''
  categoryOpen.value = true
  await nextTick()
  categoryField.value?.focus()
}

function closeCategory() {
  if (saving.value) return
  categoryOpen.value = false
  editingCategoryId.value = ''
  categoryName.value = ''
  formError.value = ''
}

async function openItem(item: StockItem | null) {
  editingItemId.value = item?.id ?? ''
  form.category_id = item?.category_id ?? groups.value[0]?.id ?? ''
  form.name = item?.name ?? ''
  form.quantity = item ? String(item.quantity) : '1'
  form.notes = item?.notes ?? ''
  formError.value = ''
  itemOpen.value = true
  await nextTick()
  itemField.value?.focus()
}

function closeItem() {
  if (saving.value) return
  itemOpen.value = false
  editingItemId.value = ''
  formError.value = ''
}

async function saveCategory() {
  const name = categoryName.value.trim()
  if (!name) {
    formError.value = 'Escribe el nombre de la categoría.'
    return
  }
  saving.value = true
  formError.value = ''
  try {
    if (editingCategory.value) {
      await adminFetch(`/admin/stock/categories/${editingCategory.value.id}`, {
        method: 'PATCH',
        body: { name },
      })
      toast.value = 'Categoría actualizada.'
    } else {
      await adminFetch('/admin/stock/categories', { method: 'POST', body: { name } })
      toast.value = 'Categoría creada.'
    }
    categoryOpen.value = false
    await load()
  } catch (error) {
    formError.value = adminErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function saveItem() {
  const quantity = Number(form.quantity)
  if (!form.category_id || !form.name.trim() || !Number.isInteger(quantity) || quantity < 0) {
    formError.value = 'Elige la categoría, el nombre y una cantidad entera.'
    return
  }
  saving.value = true
  formError.value = ''
  const body = {
    category_id: form.category_id,
    name: form.name.trim(),
    quantity,
    notes: form.notes.trim() || null,
  }
  try {
    if (editingItem.value) {
      await adminFetch(`/admin/stock/${editingItem.value.id}`, { method: 'PATCH', body })
      toast.value = 'Artículo actualizado.'
    } else {
      await adminFetch('/admin/stock', { method: 'POST', body })
      toast.value = 'Artículo agregado.'
    }
    itemOpen.value = false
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

async function removeCategory(category: StockCategory) {
  const count = items.value.filter((item) => item.category_id === category.id).length
  if (count) {
    toast.value = 'Pasa los artículos a otra categoría antes de quitarla.'
    return
  }
  if (!confirm(`¿Quitar la categoría “${category.name}”?`)) return
  try {
    await adminFetch(`/admin/stock/categories/${category.id}`, { method: 'DELETE' })
    if (editingCategoryId.value === category.id) closeCategory()
    toast.value = 'Categoría quitada.'
    await load()
  } catch (error) {
    toast.value = adminErrorMessage(error)
  }
}

function onDragStart(event: DragEvent, item: StockItem) {
  const target = event.target
  if (target instanceof Element && target.closest('button, input, textarea, select, a')) {
    event.preventDefault()
    return
  }
  draggingId.value = item.id
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', item.id)
  }
}

function onDragEnd() {
  draggingId.value = ''
  overCategoryId.value = ''
}

function onDragOver(event: DragEvent, categoryId: string) {
  event.preventDefault()
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
  overCategoryId.value = categoryId
}

function onDragLeave(event: DragEvent, categoryId: string) {
  const next = event.relatedTarget
  const current = event.currentTarget
  if (current instanceof Node && next instanceof Node && current.contains(next)) return
  if (overCategoryId.value === categoryId) overCategoryId.value = ''
}

async function onDrop(event: DragEvent, categoryId: string) {
  event.preventDefault()
  const id = event.dataTransfer?.getData('text/plain') || draggingId.value
  const item = items.value.find((row) => row.id === id)
  onDragEnd()
  if (!item || item.category_id === categoryId) return
  const previous = item.category_id
  item.category_id = categoryId
  try {
    await adminFetch(`/admin/stock/${item.id}`, {
      method: 'PATCH',
      body: { category_id: categoryId },
    })
    toast.value = 'Artículo movido.'
  } catch (error) {
    item.category_id = previous
    toast.value = adminErrorMessage(error)
  }
}

async function remove(item: StockItem) {
  if (!confirm(`¿Quitar “${item.name}” del almacén?`)) return
  try {
    await adminFetch(`/admin/stock/${item.id}`, { method: 'DELETE' })
    if (editingItemId.value === item.id) closeItem()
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
      Lo que hay en el estudio, ordenado por categoría. Arrastra un artículo a otra categoría para
      moverlo. Doble clic en un dato para cambiarlo.
    </p>
    <Teleport to="#admin-head-actions">
      <div class="price-bar-actions">
        <button class="erp-ghost" type="button" @click="openItem(null)">Agregar artículo</button>
        <button class="erp-primary" type="button" @click="openCategory(null)">
          Nueva categoría
        </button>
      </div>
    </Teleport>
    <p v-if="loadError" class="admin-error">{{ loadError }}</p>
    <section
      v-for="group in groups"
      :key="group.id"
      class="price-group"
      :class="{
        'is-drop': overCategoryId === group.id && draggingId && draggingCategoryId !== group.id,
      }"
      @dragover="onDragOver($event, group.id)"
      @dragleave="onDragLeave($event, group.id)"
      @drop="onDrop($event, group.id)"
    >
      <div class="dash-head">
        <h2>{{ group.name }}</h2>
        <div class="erp-order">
          <button class="erp-icon" type="button" @click="openCategory(group)">Editar</button>
          <button class="erp-icon" type="button" @click="removeCategory(group)">Quitar</button>
        </div>
      </div>
      <div v-if="group.items.length" class="erp-table-wrap">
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
            <tr
              v-for="item in group.items"
              :key="item.id"
              draggable="true"
              :class="{ 'is-dragging': draggingId === item.id }"
              @dragstart="onDragStart($event, item)"
              @dragend="onDragEnd"
            >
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
                  <button class="erp-icon" type="button" @click="openItem(item)">Editar</button>
                  <button class="erp-icon" type="button" @click="remove(item)">Quitar</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="admin-hint">Todavía no hay artículos en esta categoría.</p>
    </section>
    <p v-if="!loadError && !groups.length" class="admin-hint">
      Todavía no hay categorías. Crea una arriba.
    </p>

    <Teleport to="body">
      <div
        v-if="categoryOpen"
        class="admin-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="stock-category-title"
        @keydown.esc="closeCategory"
      >
        <button
          class="admin-modal-backdrop"
          type="button"
          aria-label="Cancelar"
          @click="closeCategory"
        />
        <form class="admin-modal-panel" @submit.prevent="saveCategory">
          <div class="admin-modal-head">
            <h2 id="stock-category-title">
              {{ editingCategory ? `Editar ${editingCategory.name}` : 'Nueva categoría' }}
            </h2>
          </div>
          <label class="admin-field">
            <span>Nombre</span>
            <input ref="categoryField" v-model="categoryName" required />
          </label>
          <p v-if="formError" class="admin-error">{{ formError }}</p>
          <div class="price-dialog-actions">
            <button class="erp-ghost" type="button" :disabled="saving" @click="closeCategory">
              Cancelar
            </button>
            <button class="erp-primary" type="submit" :disabled="saving">
              {{ saving ? 'Guardando…' : 'Guardar' }}
            </button>
          </div>
        </form>
      </div>
    </Teleport>

    <Teleport to="body">
      <div
        v-if="itemOpen"
        class="admin-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="stock-item-title"
        @keydown.esc="closeItem"
      >
        <button
          class="admin-modal-backdrop"
          type="button"
          aria-label="Cancelar"
          @click="closeItem"
        />
        <form class="admin-modal-panel is-wide" @submit.prevent="saveItem">
          <div class="admin-modal-head">
            <h2 id="stock-item-title">
              {{ editingItem ? `Editar ${editingItem.name}` : 'Agregar al almacén' }}
            </h2>
          </div>
          <p v-if="!categories.length" class="finance-note">Primero crea una categoría.</p>
          <div class="stock-fields">
            <label class="admin-field">
              <span>Categoría</span>
              <select v-model="form.category_id" required>
                <option value="">Elige</option>
                <option v-for="category in groups" :key="category.id" :value="category.id">
                  {{ category.name }}
                </option>
              </select>
            </label>
            <label class="admin-field">
              <span>Nombre</span>
              <input ref="itemField" v-model="form.name" required />
            </label>
            <label class="admin-field">
              <span>Cantidad</span>
              <input v-model="form.quantity" type="number" min="0" step="1" required />
            </label>
            <label class="admin-field">
              <span>Notas</span>
              <input v-model="form.notes" />
            </label>
          </div>
          <p v-if="formError" class="admin-error">{{ formError }}</p>
          <div class="price-dialog-actions">
            <button class="erp-ghost" type="button" :disabled="saving" @click="closeItem">
              Cancelar
            </button>
            <button class="erp-primary" type="submit" :disabled="saving">
              {{ saving ? 'Guardando…' : 'Guardar' }}
            </button>
          </div>
        </form>
      </div>
    </Teleport>
  </div>
</template>
