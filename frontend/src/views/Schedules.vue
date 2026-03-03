<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-gray-800">Планировщик задач</h1>
        <p class="text-sm text-gray-500 mt-1">Автоматическая генерация и рассылка отчетов по Email.</p>
      </div>
      <button @click="openCreateModal" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm font-medium transition">
        + Создать расписание
      </button>
    </div>

    <div v-if="error" class="bg-red-100 text-red-700 p-3 rounded text-sm">{{ error }}</div>

    <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
      <table class="min-w-full text-sm text-left">
        <thead class="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
          <tr>
            <th class="px-6 py-3">Реестр</th>
            <th class="px-6 py-3">Периодичность</th>
            <th class="px-6 py-3">Получатели</th>
            <th class="px-6 py-3 text-center">Статус</th>
            <th class="px-6 py-3">Последний запуск</th>
            <th class="px-6 py-3 text-right">Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading" class="text-center">
            <td colspan="6" class="py-8 text-gray-500">Загрузка данных...</td>
          </tr>
          <tr v-else-if="schedules.length === 0" class="text-center">
            <td colspan="6" class="py-8 text-gray-500">Активных расписаний нет</td>
          </tr>
          <tr v-else v-for="sch in schedules" :key="sch.id" class="border-b border-gray-100 hover:bg-gray-50 transition">
            <td class="px-6 py-3 font-medium text-gray-800">{{ sch.report_name }}</td>
            <td class="px-6 py-3">{{ translateSchedule(sch.schedule_type) }}</td>
            <td class="px-6 py-3 text-gray-600 truncate max-w-xs" :title="sch.recipient_emails">{{ sch.recipient_emails }}</td>
            <td class="px-6 py-3 text-center">
              <span v-if="sch.is_active" class="bg-green-100 text-green-800 px-2 py-1 rounded text-xs font-bold">АКТИВНО</span>
              <span v-else class="bg-gray-200 text-gray-600 px-2 py-1 rounded text-xs font-bold">ПАУЗА</span>
            </td>
            <td class="px-6 py-3 text-gray-500 text-xs">
              {{ sch.last_run_at ? new Date(sch.last_run_at).toLocaleString() : 'Никогда' }}
            </td>
            <td class="px-6 py-3 text-right space-x-2">
              <button @click="toggleActive(sch)" class="text-blue-600 hover:underline text-xs">
                {{ sch.is_active ? 'Остановить' : 'Запустить' }}
              </button>
              <button @click="deleteSchedule(sch.id)" class="text-red-600 hover:underline text-xs">Удалить</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-md shadow-xl">
        <h3 class="text-xl font-bold mb-4">Новое расписание</h3>

        <form @submit.prevent="saveSchedule" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">Выберите реестр/отчет</label>
            <select v-model="form.report" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm">
              <option value="" disabled>-- Выберите реестр --</option>
              <option v-for="r in reports" :key="r.id" :value="r.id">{{ r.name }}</option>
            </select>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700">Периодичность</label>
            <select v-model="form.schedule_type" required class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm">
              <option value="ONCE">Одиночный запуск</option>
              <option value="DAILY">Ежедневно (Раз в 24 часа)</option>
              <option value="WEEKLY">Еженедельно (Раз в 7 дней)</option>
              <option value="MONTHLY">Ежемесячно (Раз в 30 дней)</option>
            </select>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700">Email получателей (через запятую)</label>
            <textarea v-model="form.recipient_emails" required rows="3" placeholder="boss@mail.com, manager@mail.com" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm"></textarea>
          </div>

          <div class="flex items-center mt-2">
            <input v-model="form.is_active" type="checkbox" id="is_active" class="h-4 w-4 text-blue-600 rounded border-gray-300" />
            <label for="is_active" class="ml-2 block text-sm text-gray-900">Активировать сразу</label>
          </div>

          <div class="flex justify-end gap-2 mt-6">
            <button type="button" @click="showModal = false" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm">Отмена</button>
            <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm font-bold">Сохранить</button>
          </div>
        </form>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const schedules = ref([])
const reports = ref([])
const loading = ref(false)
const error = ref('')

const showModal = ref(false)
const form = ref({
  report: '',
  schedule_type: 'daily',
  recipient_emails: '',
  is_active: true
})

const fetchSchedules = async () => {
  loading.value = true
  try {
    const response = await api.get('/schedules/')
    schedules.value = response.data.results || response.data
  } catch (err) {
    error.value = 'Ошибка загрузки расписаний: ' + (err.response?.data?.detail || err.message)
  } finally {
    loading.value = false
  }
}

const fetchReports = async () => {
  try {
    const response = await api.get('/reports/')
    reports.value = response.data.results || response.data
  } catch (err) {
    console.error('Ошибка загрузки отчетов для селекта', err)
  }
}

const openCreateModal = () => {
  form.value = { report: '', schedule_type: 'daily', recipient_emails: '', is_active: true }
  showModal.value = true
}

const saveSchedule = async () => {
  try {
    await api.post('/schedules/', form.value)
    showModal.value = false
    fetchSchedules()
    alert('Расписание успешно создано!')
  } catch (err) {
    alert('Ошибка создания: ' + JSON.stringify(err.response?.data || err.message))
  }
}

const deleteSchedule = async (id) => {
  if (!confirm('Вы уверены, что хотите удалить расписание?')) return
  try {
    await api.delete(`/schedules/${id}/`)
    fetchSchedules()
  } catch (err) {
    alert('Ошибка удаления: ' + (err.response?.data?.detail || err.message))
  }
}

const toggleActive = async (sch) => {
  try {
    await api.patch(`/schedules/${sch.id}/`, { is_active: !sch.is_active })
    sch.is_active = !sch.is_active
  } catch (err) {
    alert('Ошибка изменения статуса: ' + (err.response?.data?.detail || err.message))
  }
}

const translateSchedule = (type) => {
  const map = {
    'ONCE': 'Одиночный запуск',
    'DAILY': 'Каждый день',
    'WEEKLY': 'Каждую неделю',
    'MONTHLY': 'Каждый месяц'
  }
  return map[type] || type
}

onMounted(() => {
  fetchSchedules()
  fetchReports()
})
</script>