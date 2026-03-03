<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-gray-800">
          Данные реестра: <span class="text-blue-600">{{ report?.name || 'Загрузка...' }}</span>
        </h1>
        <p class="text-sm text-gray-500 mt-1" v-if="report">{{ report.description }}</p>
      </div>
      <router-link to="/reports" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm font-medium transition">
        ← Назад к реестрам
      </router-link>
    </div>

    <div v-if="error" class="bg-red-100 text-red-700 p-3 rounded text-sm">{{ error }}</div>

    <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
      <table class="min-w-full text-sm text-left">
        <thead class="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
          <tr>
            <th class="px-6 py-3 w-16 text-center">ID</th>
            <th v-for="col in columns" :key="col.key" class="px-6 py-3">{{ col.label }}</th>
            <th class="px-6 py-3 w-48 text-right">Дата записи</th>
            <th class="px-6 py-3 w-48 text-right">Создал</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading" class="text-center">
            <td :colspan="columns.length + 2" class="py-8 text-gray-500">Загрузка данных...</td>
          </tr>
          <tr v-else-if="rows.length === 0" class="text-center">
            <td :colspan="columns.length + 2" class="py-8 text-gray-500">В этом реестре пока нет записей.</td>
          </tr>
          <tr v-else v-for="row in rows" :key="row.id" class="border-b border-gray-100 hover:bg-gray-50 transition">
            <td class="px-6 py-3 text-center text-gray-500">#{{ row.id }}</td>
            <td v-for="col in columns" :key="col.key" class="px-6 py-3">
              {{ row.data[col.key] || '—' }}
            </td>
            <td class="px-6 py-3 text-right text-gray-500 text-xs">
              {{ new Date(row.created_at).toLocaleString() }}
            </td>
            <td class="px-6 py-3 text-right text-gray-500 text-xs">
              {{ row.login }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="flex justify-between items-center bg-white p-4 rounded border border-gray-200 shadow-sm" v-if="totalPages > 1">
      <button @click="changePage(currentPage - 1)" :disabled="!prevPageUrl" class="px-4 py-2 border rounded text-sm disabled:opacity-50">Назад</button>
      <span class="text-sm font-medium">Страница {{ currentPage }}</span>
      <button @click="changePage(currentPage + 1)" :disabled="!nextPageUrl" class="px-4 py-2 border rounded text-sm disabled:opacity-50">Вперед</button>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const reportId = route.params.id

const report = ref(null)
const columns = ref([])
const rows = ref([])
const loading = ref(false)
const error = ref('')

// Для пагинации
const currentPage = ref(1)
const totalPages = ref(1)
const nextPageUrl = ref(null)
const prevPageUrl = ref(null)

const fetchReportAndData = async () => {
  loading.value = true
  error.value = ''
  try {
    // 1. Получаем структуру колонок
    const reportRes = await api.get(`/reports/${reportId}/`)
    report.value = reportRes.data
    columns.value = report.value.definition.columns || []

    // 2. Получаем сами данные (с пагинацией)
    await loadData(1)
  } catch (err) {
    error.value = 'Ошибка загрузки реестра: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const loadData = async (page) => {
  loading.value = true
  try {
    const dataRes = await api.get(`/reports/${reportId}/fetch_data/?page=${page}`)
    // DRF возвращает объект { count, next, previous, results } если включена пагинация
    if (dataRes.data.results !== undefined) {
      rows.value = dataRes.data.results
      nextPageUrl.value = dataRes.data.next
      prevPageUrl.value = dataRes.data.previous
      currentPage.value = page
      // Предполагаем размер страницы 1000, как мы указали в backend
      totalPages.value = Math.ceil(dataRes.data.count / 1000) || 1
    } else {
      // Если пагинации нет (fallback)
      rows.value = dataRes.data
    }
  } catch (err) {
    error.value = 'Ошибка загрузки строк: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const changePage = (newPage) => {
  if (newPage > 0 && newPage <= totalPages.value) {
    loadData(newPage)
  }
}

onMounted(() => {
  fetchReportAndData()
})
</script>