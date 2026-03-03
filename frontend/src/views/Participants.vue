<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-800">Реестр участников</h1>
      <div class="space-x-2 flex items-center">
        <button @click="showCreateModal = true" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm transition font-medium">
          + Добавить
        </button>

        <input type="file" ref="fileInput" class="hidden" accept=".csv" @change="handleFileUpload" />

        <button @click="triggerFileInput" class="bg-yellow-500 hover:bg-yellow-600 text-white px-4 py-2 rounded text-sm transition font-medium" :disabled="isImporting">
          <span v-if="isImporting">Загрузка...</span>
          <span v-else>Импорт CSV</span>
        </button>

        <button @click="downloadFile('/participants/export_csv/', 'participants.csv')" class="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded text-sm transition">Экспорт CSV</button>
        <button @click="downloadFile('/participants/export_excel/', 'participants.xlsx')" class="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded text-sm transition">Экспорт Excel</button>
      </div>
    </div>

    <div class="bg-white p-4 rounded shadow-sm flex gap-4 border border-gray-200">
      <input v-model="filters.region" placeholder="Регион..." class="border border-gray-300 rounded px-3 py-1.5 text-sm w-1/4" />
      <select v-model="filters.status__code" class="border border-gray-300 rounded px-3 py-1.5 text-sm w-1/4">
        <option value="">Все статусы</option>
        <option v-for="s in statuses" :key="s.code" :value="s.code">{{ s.title }}</option>
      </select>
      <select v-model="filters.category__name" class="border border-gray-300 rounded px-3 py-1.5 text-sm w-1/4">
        <option value="">Все категории</option>
        <option v-for="c in categories" :key="c.name" :value="c.name">{{ c.name }}</option>
      </select>
      <button @click="fetchParticipants" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-1.5 rounded text-sm">Применить</button>
      <button @click="clearFilters" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-1.5 rounded text-sm">Сбросить</button>
    </div>

    <div v-if="error" class="bg-red-100 text-red-700 p-3 rounded text-sm">{{ error }}</div>

    <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
      <table class="min-w-full text-sm text-left">
        <thead class="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
          <tr>
            <th class="px-6 py-3">ФИО</th>
            <th class="px-6 py-3">Email</th>
            <th class="px-6 py-3">Телефон</th>
            <th class="px-6 py-3">Регион</th>
            <th class="px-6 py-3">Статус</th>
            <th class="px-6 py-3">Категория</th>
            <th class="px-6 py-3 text-right">Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading" class="text-center">
            <td colspan="7" class="py-8 text-gray-500">Загрузка данных...</td>
          </tr>
          <tr v-else-if="participants.length === 0" class="text-center">
            <td colspan="7" class="py-8 text-gray-500">Ничего не найдено</td>
          </tr>
          <tr v-else v-for="p in participants" :key="p.id" class="border-b border-gray-100 hover:bg-gray-50 transition">
            <td class="px-6 py-3 font-medium">{{ p.last_name }} {{ p.first_name }}</td>
            <td class="px-6 py-3">{{ p.email }}</td>
            <td class="px-6 py-3">{{ p.phone }}</td>
            <td class="px-6 py-3">{{ p.region }}</td>
            <td class="px-6 py-3">
              <span class="bg-blue-100 text-blue-800 px-2 py-0.5 rounded text-xs">{{ p.status }}</span>
            </td>
            <td class="px-6 py-3">{{ p.category }}</td>
            <td class="px-6 py-3 text-right">
              <button @click="deleteParticipant(p.id)" class="text-red-600 hover:underline text-xs">Удалить</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showCreateModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-lg shadow-xl">
        <h3 class="text-xl font-bold mb-4">Новый участник</h3>

        <form @submit.prevent="createParticipant" class="space-y-4">
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700">Имя</label>
              <input v-model="newParticipant.first_name" type="text" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700">Фамилия</label>
              <input v-model="newParticipant.last_name" type="text" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700">Email</label>
            <input v-model="newParticipant.email" type="email" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700">Телефон</label>
              <input v-model="newParticipant.phone" type="text" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700">Регион</label>
              <input v-model="newParticipant.region" type="text" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700">Статус</label>
              <select v-model="newParticipant.status" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm">
                <option v-for="s in statuses" :key="s.code" :value="s.code">{{ s.title }}</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700">Категория</label>
              <select v-model="newParticipant.category" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm">
                <option v-for="c in categories" :key="c.name" :value="c.name">{{ c.name }}</option>
              </select>
            </div>
          </div>

          <div class="flex justify-end gap-2 mt-6">
            <button type="button" @click="showCreateModal = false" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm">Отмена</button>
            <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm">Сохранить</button>
          </div>
        </form>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const participants = ref([])
const categories = ref([])
const statuses = ref([])
const loading = ref(false)
const error = ref('')

// Состояние модального окна создания
const showCreateModal = ref(false)
const newParticipant = ref({
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  region: '',
  status: '',
  category: ''
})

// Состояние и ссылки для импорта
const fileInput = ref(null)
const isImporting = ref(false)

const filters = ref({
  region: '',
  status__code: '',
  category__name: ''
})

const fetchDictionaries = async () => {
  try {
    const [catRes, statRes] = await Promise.all([
      api.get('/categories/'),
      api.get('/statuses/')
    ])
    categories.value = catRes.data
    statuses.value = statRes.data
  } catch (err) {
    console.error('Ошибка загрузки справочников', err)
  }
}

const fetchParticipants = async () => {
  loading.value = true
  error.value = ''
  try {
    const params = new URLSearchParams()
    if (filters.value.region) params.append('region', filters.value.region)
    if (filters.value.status__code) params.append('status__code', filters.value.status__code)
    if (filters.value.category__name) params.append('category__name', filters.value.category__name)

    const response = await api.get(`/participants/?${params.toString()}`)
    participants.value = response.data.results || response.data
  } catch (err) {
    error.value = 'Ошибка загрузки участников: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const createParticipant = async () => {
  try {
    await api.post('/participants/', newParticipant.value)
    showCreateModal.value = false
    newParticipant.value = { first_name: '', last_name: '', email: '', phone: '', region: '', status: '', category: '' }
    fetchParticipants()
    alert('Участник успешно добавлен!')
  } catch (err) {
    alert('Ошибка создания: ' + JSON.stringify(err.response?.data || err.message))
  }
}

const clearFilters = () => {
  filters.value = { region: '', status__code: '', category__name: '' }
  fetchParticipants()
}

const deleteParticipant = async (id) => {
  if (!confirm('Вы уверены, что хотите удалить участника?')) return
  try {
    await api.delete(`/participants/${id}/`)
    fetchParticipants()
  } catch (err) {
    alert('Ошибка удаления: ' + (err.response?.data?.detail || err.message))
  }
}

// --- Функционал загрузки/выгрузки файлов ---

const downloadFile = async (url, filename) => {
  try {
    const response = await api.get(url, { responseType: 'blob' })
    const blob = new Blob([response.data])
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = filename
    link.click()
  } catch (err) {
    alert('Ошибка экспорта: ' + err.message)
  }
}

const triggerFileInput = () => {
  if (fileInput.value) {
    fileInput.value.click() // Симулируем клик по скрытому инпуту
  }
}

const handleFileUpload = async (event) => {
  const file = event.target.files[0]
  if (!file) return

  const formData = new FormData()
  formData.append('file', file)

  isImporting.value = true
  try {
    const response = await api.post('/participants/import_csv/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    alert(`Импорт успешно завершен! Загружено записей: ${response.data.count}`)
    fetchParticipants() // Обновляем таблицу, чтобы показать новых участников
  } catch (err) {
    alert('Ошибка импорта: ' + (err.response?.data?.message || err.message))
  } finally {
    isImporting.value = false
    event.target.value = '' // Сбрасываем инпут, чтобы можно было загрузить тот же файл еще раз, если нужно
  }
}

onMounted(() => {
  fetchDictionaries()
  fetchParticipants()
})
</script>