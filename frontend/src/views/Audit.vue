<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-gray-800">Журнал безопасности (Аудит)</h1>
        <p class="text-sm text-gray-500 mt-1">Отслеживание всех критичных действий в системе в реальном времени.</p>
      </div>
      <button @click="fetchLogs" class="bg-blue-100 text-blue-700 hover:bg-blue-200 px-4 py-2 rounded text-sm font-medium transition">
        Обновить журнал
      </button>
    </div>

    <div v-if="error" class="bg-red-100 text-red-700 p-3 rounded text-sm">{{ error }}</div>

    <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
      <table class="min-w-full text-sm text-left">
        <thead class="bg-gray-800 text-white font-medium">
          <tr>
            <th class="px-6 py-3">Время (МСК)</th>
            <th class="px-6 py-3">Пользователь</th>
            <th class="px-6 py-3">Событие</th>
            <th class="px-6 py-3">Объект</th>
            <th class="px-6 py-3">IP Адрес</th>
            <th class="px-6 py-3">Статус</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading" class="text-center">
            <td colspan="6" class="py-8 text-gray-500">Чтение защищенного журнала...</td>
          </tr>
          <tr v-else-if="logs.length === 0" class="text-center">
            <td colspan="6" class="py-8 text-gray-500">Журнал пуст</td>
          </tr>
          <tr v-else v-for="log in logs" :key="log.id" class="border-b border-gray-100 hover:bg-gray-50 font-mono text-xs">
            <td class="px-6 py-3 text-gray-600">{{ new Date(log.timestamp).toLocaleString() }}</td>
            <td class="px-6 py-3 font-bold text-blue-800">{{ log.user || 'Система' }}</td>
            <td class="px-6 py-3">
              <span :class="getOperationColor(log.operation_type)" class="px-2 py-0.5 rounded font-bold">
                {{ log.operation_type }}
              </span>
            </td>
            <td class="px-6 py-3 text-gray-500">{{ log.object_type }} [ID: {{ log.object_id }}]</td>
            <td class="px-6 py-3 text-gray-500">{{ log.ip_address || 'Неизвестно' }}</td>
            <td class="px-6 py-3">
              <span v-if="log.status === 'SUCCESS'" class="text-green-600 font-bold">УСПЕХ</span>
              <span v-else class="text-red-600 font-bold">ОШИБКА</span>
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

const logs = ref([])
const loading = ref(false)
const error = ref('')

const fetchLogs = async () => {
  loading.value = true
  error.value = ''
  try {
    const response = await api.get('/audit-logs/')
    logs.value = response.data.results || response.data
  } catch (err) {
    error.value = 'Ошибка загрузки логов: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const getOperationColor = (op) => {
  switch(op) {
    case 'CREATE': return 'bg-green-100 text-green-800'
    case 'UPDATE': return 'bg-yellow-100 text-yellow-800'
    case 'DELETE': return 'bg-red-100 text-red-800'
    case 'EXPORT': return 'bg-purple-100 text-purple-800'
    case 'RESTORE': return 'bg-blue-100 text-blue-800'
    default: return 'bg-gray-100 text-gray-800'
  }
}

onMounted(() => {
  fetchLogs()
})
</script>