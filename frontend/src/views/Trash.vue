<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-800">Корзина (Удаленные записи)</h1>
      <button @click="fetchDeletedParticipants" class="bg-blue-100 text-blue-700 hover:bg-blue-200 px-4 py-2 rounded text-sm font-medium transition">
        Обновить список
      </button>
    </div>

    <div v-if="error" class="bg-red-100 text-red-700 p-3 rounded text-sm">{{ error }}</div>

    <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
      <table class="min-w-full text-sm text-left">
        <thead class="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
          <tr>
            <th class="px-6 py-3">ФИО</th>
            <th class="px-6 py-3">Email</th>
            <th class="px-6 py-3">Телефон</th>
            <th class="px-6 py-3">Дата удаления</th>
            <th class="px-6 py-3 text-right">Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading" class="text-center">
            <td colspan="5" class="py-8 text-gray-500">Загрузка данных...</td>
          </tr>
          <tr v-else-if="participants.length === 0" class="text-center">
            <td colspan="5" class="py-8 text-gray-500">Корзина пуста</td>
          </tr>
          <tr v-else v-for="p in participants" :key="p.id" class="border-b border-gray-100 hover:bg-red-50 transition opacity-80">
            <td class="px-6 py-3 font-medium text-gray-700">{{ p.last_name }} {{ p.first_name }}</td>
            <td class="px-6 py-3 text-gray-600">{{ p.email }}</td>
            <td class="px-6 py-3 text-gray-600">{{ p.phone }}</td>
            <td class="px-6 py-3 text-red-600 font-medium">{{ p.deleted_at ? new Date(p.deleted_at).toLocaleString() : 'Неизвестно' }}</td>
            <td class="px-6 py-3 text-right">
              <button @click="restoreParticipant(p.id)" class="bg-green-100 text-green-700 hover:bg-green-200 px-3 py-1 rounded text-xs font-bold transition">
                Восстановить
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const participants = ref([])
const loading = ref(false)
const error = ref('')

const fetchDeletedParticipants = async () => {
  loading.value = true
  error.value = ''
  try {
    const response = await api.get('/participants/deleted/')
    participants.value = response.data.results || response.data
  } catch (err) {
    error.value = 'Ошибка загрузки корзины: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const restoreParticipant = async (id) => {
  if (!confirm('Восстановить этого участника в основном реестре?')) return
  try {
    await api.post(`/participants/${id}/restore/`)
    alert('Участник успешно восстановлен!')
    fetchDeletedParticipants()
  } catch (err) {
    alert('Ошибка восстановления: ' + (err.response?.data?.detail || err.message))
  }
}

onMounted(() => {
  fetchDeletedParticipants()
})
</script>