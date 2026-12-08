<script setup lang="ts">
import { adminErrorMessage, adminFetch, useAdminSession } from '~/composables/useAdminApi'

definePageMeta({ layout: 'admin' })
interface Account {
  id: string
  email: string
  full_name: string
  role: 'admin' | 'superadmin'
  is_active: boolean
}
const toast = useState('admin-toast', () => '')
const { user } = useAdminSession()
const error = ref('')
const editError = ref('')
const saving = ref(false)
const accounts = ref(await adminFetch<Account[]>('/admin/users'))
const editingId = ref('')
const form = reactive({
  email: '',
  full_name: '',
  password: '',
  role: 'admin' as 'admin' | 'superadmin',
})
const edit = reactive({
  email: '',
  full_name: '',
  password: '',
})

const editing = computed(() => accounts.value.find((account) => account.id === editingId.value))

function startEdit(account: Account) {
  editingId.value = account.id
  edit.email = account.email
  edit.full_name = account.full_name
  edit.password = ''
  editError.value = ''
}

function cancelEdit() {
  editingId.value = ''
  edit.password = ''
  editError.value = ''
}

async function create() {
  error.value = ''
  try {
    const created = await adminFetch<Account>('/admin/users', { method: 'POST', body: form })
    accounts.value.push(created)
    form.email = ''
    form.full_name = ''
    form.password = ''
    toast.value = 'Cuenta creada.'
  } catch (reason) {
    error.value = adminErrorMessage(reason)
  }
}

async function saveCell(account: Account, field: 'full_name' | 'email', value: string) {
  const text = value.trim()
  if (!text) {
    toast.value = field === 'email' ? 'Escribe un correo.' : 'Escribe un nombre.'
    return
  }
  try {
    const updated = await adminFetch<Account>(`/admin/users/${account.id}`, {
      method: 'PATCH',
      body: { [field]: text },
    })
    const index = accounts.value.findIndex((item) => item.id === updated.id)
    if (index >= 0) accounts.value[index] = updated
    if (user.value?.id === updated.id) {
      user.value = { ...user.value, email: updated.email, full_name: updated.full_name }
    }
    toast.value = 'Dato actualizado.'
  } catch (reason) {
    toast.value = adminErrorMessage(reason)
  }
}

async function toggle(account: Account) {
  if (account.is_active && !confirm(`¿Desactivar la cuenta de ${account.full_name}?`)) return
  const updated = await adminFetch<Account>(`/admin/users/${account.id}`, {
    method: 'PATCH',
    body: { is_active: !account.is_active },
  })
  account.is_active = updated.is_active
}

async function saveEdit() {
  const account = editing.value
  if (!account) return
  const email = edit.email.trim()
  const fullName = edit.full_name.trim()
  const password = edit.password
  if (!email || !fullName) {
    editError.value = 'Escribe el nombre y el correo.'
    return
  }
  if (password && password.length < 8) {
    editError.value = 'La contraseña necesita al menos 8 caracteres.'
    return
  }
  saving.value = true
  editError.value = ''
  try {
    const updated = await adminFetch<Account>(`/admin/users/${account.id}`, {
      method: 'PATCH',
      body: { email, full_name: fullName },
    })
    if (password) {
      await adminFetch(`/admin/users/${account.id}/password`, {
        method: 'POST',
        body: { new_password: password },
      })
    }
    const index = accounts.value.findIndex((item) => item.id === updated.id)
    if (index >= 0) accounts.value[index] = updated
    if (user.value?.id === updated.id) {
      user.value = { ...user.value, email: updated.email, full_name: updated.full_name }
    }
    toast.value = password ? 'Usuario y contraseña actualizados.' : 'Usuario actualizado.'
    cancelEdit()
  } catch (reason) {
    editError.value = adminErrorMessage(reason)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <p class="finance-note">Doble clic en el nombre o el correo para cambiarlo.</p>
    <div v-if="accounts.length" class="erp-table-wrap">
      <table class="erp-table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Correo</th>
            <th>Rol</th>
            <th>Estado</th>
            <th><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="account in accounts" :key="account.id">
            <td>
              <AdminInlineEdit
                :text="account.full_name"
                label="nombre"
                @save="saveCell(account, 'full_name', $event)"
              >
                <strong>{{ account.full_name }}</strong>
              </AdminInlineEdit>
            </td>
            <td>
              <AdminInlineEdit
                :text="account.email"
                label="correo"
                type="email"
                inputmode="email"
                @save="saveCell(account, 'email', $event)"
              >
                <span class="erp-muted">{{ account.email }}</span>
              </AdminInlineEdit>
            </td>
            <td>{{ account.role === 'superadmin' ? 'Administración' : 'Estudio' }}</td>
            <td>
              <span class="erp-status" :data-status="account.is_active ? 'published' : 'hidden'">
                {{ account.is_active ? 'Activo' : 'Inactivo' }}
              </span>
            </td>
            <td>
              <div class="erp-order">
                <button class="erp-icon" type="button" @click="startEdit(account)">Editar</button>
                <button class="erp-icon" type="button" @click="toggle(account)">
                  {{ account.is_active ? 'Desactivar' : 'Activar' }}
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <form v-if="editing" class="account-edit" @submit.prevent="saveEdit">
      <h2>Editar {{ editing.full_name }}</h2>
      <label class="admin-field">
        <span>Nombre</span>
        <input v-model="edit.full_name" required />
      </label>
      <label class="admin-field">
        <span>Correo</span>
        <input v-model="edit.email" type="email" autocomplete="off" required />
      </label>
      <label class="admin-field">
        <span>Contraseña nueva</span>
        <input
          v-model="edit.password"
          type="password"
          minlength="8"
          autocomplete="new-password"
          placeholder="Déjala vacía si no cambia"
        />
      </label>
      <p v-if="editError" class="admin-error">{{ editError }}</p>
      <div class="finance-actions">
        <button class="erp-primary" type="submit" :disabled="saving">Guardar</button>
        <button class="erp-ghost" type="button" @click="cancelEdit">Cancelar</button>
      </div>
    </form>

    <h2>Nueva cuenta</h2>
    <form @submit.prevent="create">
      <label class="admin-field">Nombre <input v-model="form.full_name" required /></label>
      <label class="admin-field">Correo <input v-model="form.email" type="email" required /></label>
      <label class="admin-field">
        Contraseña <input v-model="form.password" type="password" minlength="8" required />
      </label>
      <label class="admin-field">
        Rol
        <select v-model="form.role">
          <option value="admin">Admin</option>
          <option value="superadmin">Superadmin</option>
        </select>
      </label>
      <p v-if="error" class="admin-error">{{ error }}</p>
      <button class="admin-save" type="submit">Crear</button>
    </form>
  </div>
</template>
