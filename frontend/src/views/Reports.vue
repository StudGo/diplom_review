<template>
  <div class="space-y-8">

    <div>
      <h1 class="text-2xl font-bold text-gray-800 mb-4">Динамические отчеты (Реестры)</h1>

      <div class="bg-white p-6 rounded shadow border border-gray-200 mb-6">
        <h2 class="text-lg font-semibold mb-3">Создать новый реестр</h2>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">Название реестра</label>
            <input v-model="newReport.name" type="text" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm" />
          </div>
          <div class="flex flex-col mt-6 space-y-2">
            <div class="flex items-center">
              <input v-model="newReport.is_public" type="checkbox" class="h-4 w-4 text-blue-600 rounded border-gray-300" />
              <label class="ml-2 block text-sm text-gray-900">Сделать общедоступным (Public)</label>
            </div>
            <div class="flex items-center">
              <input v-model="newReport.is_hidden" type="checkbox" class="h-4 w-4 text-blue-600 rounded border-gray-300" />
              <label class="ml-2 block text-sm text-gray-900">Скрыть реестр из общего списка</label>
            </div>
          </div>
        </div>

        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-2">Структура колонок</label>
          <div v-for="(col, idx) in newReport.columns" :key="idx" class="flex gap-2 mb-2">
            <input v-model="col.key" placeholder="System Key (например: phone)" class="w-1/3 px-3 py-1.5 border border-gray-300 rounded text-sm" />
            <input v-model="col.label" placeholder="Название (например: Номер телефона)" class="w-1/2 px-3 py-1.5 border border-gray-300 rounded text-sm" />
            <button @click="removeColumn(idx)" class="bg-red-100 text-red-600 px-3 py-1 rounded text-sm hover:bg-red-200">X</button>
          </div>
          <button @click="addColumn" class="mt-2 text-sm text-blue-600 hover:underline">+ Добавить колонку</button>
        </div>
        <button @click="createReport" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm font-medium">Создать реестр</button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div v-for="r in dynamicReports" :key="r.id" class="bg-white border border-gray-200 p-4 rounded shadow-sm relative">
          <div v-if="r.can_manage" class="absolute top-4 right-4 flex space-x-2">
            <button @click="toggleHidden(r)" :class="r.is_hidden ? 'text-gray-400' : 'text-blue-600'" class="hover:text-blue-800 transition" title="Скрыть/Показать">
              <span v-if="r.is_hidden">👁️‍🗨️ Скрыт</span>
              <span v-else>👁️ Видим</span>
            </button>
            <button @click="openAccessModal(r)" class="text-gray-500 hover:text-gray-800 transition" title="Настройки доступа">
              ⚙️ Права
            </button>
          </div>

          <h3 class="font-bold text-lg text-blue-800">{{ r.name }}</h3>
          <p class="text-xs text-gray-500 mb-4">
            Создан: {{ new Date(r.created_at).toLocaleDateString() }} |
            Доступ: {{ r.is_public ? 'Публичный' : 'Приватный' }}
          </p>

          <div class="flex flex-wrap gap-2 mt-2">
            <button v-if="r.can_edit_data" @click="openAddDataModal(r)" class="bg-green-100 text-green-700 hover:bg-green-200 px-3 py-1.5 rounded text-sm font-medium">Добавить данные</button>

            <router-link :to="`/reports/${r.id}/data`" class="bg-blue-100 text-blue-700 hover:bg-blue-200 px-3 py-1.5 rounded text-sm font-medium">Смотреть данные</router-link>
            <button @click="openExportModal(r, 'excel')" class="bg-gray-100 text-gray-700 hover:bg-gray-200 px-3 py-1.5 rounded text-sm font-medium">Выгрузить</button>
          </div>
        </div>
      </div>
    </div>

    <hr class="border-gray-300" />

    <div>
      <div class="flex justify-between items-center mb-4">
        <h2 class="text-xl font-bold text-gray-800">Архив готовых файлов (Выгрузки)</h2>
        <button @click="fetchGeneratedFiles" class="bg-blue-100 text-blue-700 hover:bg-blue-200 px-4 py-2 rounded text-sm font-medium transition">
          Обновить список
        </button>
      </div>

      <div class="bg-white rounded shadow overflow-x-auto border border-gray-200">
        <table class="min-w-full text-sm text-left">
          <thead class="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
            <tr>
              <th class="px-6 py-3">ID</th>
              <th class="px-6 py-3">Название реестра</th>
              <th class="px-6 py-3">Формат</th>
              <th class="px-6 py-3">Время создания</th>
              <th class="px-6 py-3 text-right">Файл</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="generatedFiles.length === 0" class="text-center">
              <td colspan="5" class="py-8 text-gray-500">Архив пуст. Запустите выгрузку любого реестра.</td>
            </tr>
            <tr v-else v-for="file in generatedFiles" :key="file.id" class="border-b border-gray-100 hover:bg-gray-50 transition">
              <td class="px-6 py-3 text-gray-500">#{{ file.id }}</td>
              <td class="px-6 py-3 font-medium text-gray-800">{{ file.report_name }}</td>
              <td class="px-6 py-3">
                <span class="bg-gray-100 text-gray-600 px-2 py-1 rounded text-xs font-bold uppercase border border-gray-200">
                  {{ file.format_type }}
                </span>
              </td>
              <td class="px-6 py-3 text-gray-500 text-xs">
                {{ new Date(file.created_at).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute:'2-digit' }) }}
              </td>
              <td class="px-6 py-3 text-right">
                <a v-if="file.file" :href="formatFileUrl(file.file)" target="_blank" class="bg-green-100 text-green-700 hover:bg-green-200 px-3 py-1.5 rounded text-sm font-bold transition">
                  Скачать
                </a>
                <span v-else class="text-gray-400 text-xs">Файл недоступен</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="showExportModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-md shadow-xl">
        <h3 class="text-xl font-bold mb-4">Выгрузка отчета</h3>
        <p class="text-sm text-gray-600 mb-4">Отчет будет сформирован в фоновом режиме. Вы можете скачать его позже или получить на почту.</p>

        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">Email для получения (необязательно)</label>
            <input v-model="exportParams.email" type="email" placeholder="example@mail.ru" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
          </div>
        </div>

        <div class="flex justify-end gap-2 mt-6">
          <button @click="showExportModal = false" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm">Отмена</button>
          <button @click="confirmExport" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm font-bold">Начать экспорт</button>
        </div>
      </div>
    </div>

    <div v-if="showAccessModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-2xl shadow-xl">
        <h3 class="text-xl font-bold mb-4">Права доступа: {{ currentAccessReport?.name }}</h3>

        <div class="flex gap-2 mb-6 p-4 bg-gray-50 rounded border border-gray-200">
          <select v-model="newAccess.user" class="flex-grow border border-gray-300 rounded px-3 py-2 text-sm">
            <option value="" disabled>Выберите пользователя</option>
            <option v-for="u in users" :key="u.id" :value="u.id">{{ u.first_name }} {{ u.last_name }} ({{ u.username }})</option>
          </select>
          <select v-model="newAccess.access_level" class="border border-gray-300 rounded px-3 py-2 text-sm">
            <option value="READ">Чтение</option>
            <option value="WRITE">Чтение и Запись</option>
          </select>
          <button @click="grantAccess" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm">Выдать</button>
        </div>

        <div class="max-h-60 overflow-y-auto border rounded">
          <table class="min-w-full text-sm text-left">
            <thead class="bg-gray-100">
              <tr>
                <th class="px-4 py-2">Пользователь</th>
                <th class="px-4 py-2">Уровень</th>
                <th class="px-4 py-2 text-right">Действие</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="reportAccesses.length === 0">
                <td colspan="3" class="px-4 py-4 text-center text-gray-500">Доступы не настроены (только создатель)</td>
              </tr>
              <tr v-for="acc in reportAccesses" :key="acc.id" class="border-t">
                <td class="px-4 py-2 font-medium">{{ acc.username }}</td>
                <td class="px-4 py-2">{{ acc.access_level === 'WRITE' ? 'Запись' : 'Чтение' }}</td>
                <td class="px-4 py-2 text-right">
                  <button @click="revokeAccess(acc.id)" class="text-red-600 hover:underline">Удалить</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="flex justify-end mt-4">
          <button @click="showAccessModal = false" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm">Закрыть</button>
        </div>
      </div>
    </div>

    <div v-if="selectedReport" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-40">
      <div class="bg-white rounded-lg p-6 w-full max-w-lg shadow-xl">
        <h3 class="text-xl font-bold mb-4">Ввод данных: {{ selectedReport.name }}</h3>
        <div class="space-y-3 mb-6">
          <div v-for="col in selectedReport.definition.columns" :key="col.key">
            <label class="block text-sm font-medium text-gray-700">{{ col.label }}</label>
            <input v-model="rowData[col.key]" type="text" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
          </div>
        </div>
        <div class="flex justify-end gap-2">
          <button @click="selectedReport = null" class="bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded text-sm">Отмена</button>
          <button @click="submitData" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm">Сохранить строку</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const dynamicReports = ref([])
const generatedFiles = ref([])

const newReport = ref({
  name: '',
  is_public: false,
  is_hidden: false,
  columns: [{ key: 'phone', label: 'Номер телефона' }]
})

const selectedReport = ref(null)
const rowData = ref({})

const showAccessModal = ref(false)
const currentAccessReport = ref(null)
const reportAccesses = ref([])
const users = ref([])
const newAccess = ref({ user: '', access_level: 'READ' })

const showExportModal = ref(false)
const exportParams = ref({
  reportId: null,
  format: 'excel',
  email: ''
})

const addColumn = () => newReport.value.columns.push({ key: '', label: '' })
const removeColumn = (idx) => newReport.value.columns.splice(idx, 1)

// НОВАЯ ФУНКЦИЯ: Умный парсинг ссылки на файл
const formatFileUrl = (url) => {
  if (!url) return '#';
  try {
    // Вытаскиваем только путь к файлу (например, /media/exports/...),
    // игнорируя кривой домен внутреннего докера web:8000
    const urlObj = new URL(url);
    return urlObj.pathname;
  } catch (e) {
    return url;
  }
}

const fetchReports = async () => {
  try {
    const res = await api.get('/reports/')
    dynamicReports.value = res.data.results ? res.data.results.filter(r => r.report_type === 'DYNAMIC') : res.data.filter(r => r.report_type === 'DYNAMIC')
  } catch (err) {
    console.error('Ошибка загрузки отчетов', err)
  }
}

const fetchGeneratedFiles = async () => {
  try {
    const res = await api.get('/generated-reports/')
    generatedFiles.value = res.data.results || res.data
  } catch (err) {
    console.error('Ошибка загрузки архива файлов', err)
  }
}

const toggleHidden = async (report) => {
  try {
    await api.patch(`/reports/${report.id}/`, { is_hidden: !report.is_hidden })
    report.is_hidden = !report.is_hidden
  } catch (err) {
    alert('Ошибка обновления статуса: ' + (err.response?.data?.detail || err.message))
  }
}

const openAccessModal = async (report) => {
  currentAccessReport.value = report
  showAccessModal.value = true
  try {
    const [accRes, userRes] = await Promise.all([
      api.get('/report-access/'),
      api.get('/users/')
    ])
    const allAccesses = accRes.data.results || accRes.data
    reportAccesses.value = allAccesses.filter(a => a.report === report.id)
    users.value = userRes.data.results || userRes.data
  } catch (err) {
    console.error('Ошибка загрузки прав', err)
  }
}

const grantAccess = async () => {
  if (!newAccess.value.user) return alert('Выберите пользователя')
  try {
    await api.post('/report-access/', {
      report: currentAccessReport.value.id,
      user: newAccess.value.user,
      access_level: newAccess.value.access_level
    })
    const accRes = await api.get('/report-access/')
    const allAccesses = accRes.data.results || accRes.data
    reportAccesses.value = allAccesses.filter(a => a.report === currentAccessReport.value.id)
    newAccess.value.user = ''
  } catch (err) {
    alert('Ошибка выдачи прав: ' + JSON.stringify(err.response?.data || err.message))
  }
}

const revokeAccess = async (accessId) => {
  try {
    await api.delete(`/report-access/${accessId}/`)
    reportAccesses.value = reportAccesses.value.filter(a => a.id !== accessId)
  } catch (err) {
    alert('Ошибка удаления прав: ' + (err.response?.data?.detail || err.message))
  }
}

const createReport = async () => {
  if (!newReport.value.name) return alert('Укажите название реестра')
  try {
    await api.post('/reports/', {
      name: newReport.value.name,
      report_type: 'DYNAMIC',
      is_public: newReport.value.is_public,
      is_hidden: newReport.value.is_hidden,
      definition: { columns: newReport.value.columns }
    })
    newReport.value.name = ''
    fetchReports()
    alert('Реестр успешно создан!')
  } catch (err) {
    alert('Ошибка создания: ' + JSON.stringify(err.response?.data || err.message))
  }
}

const openAddDataModal = (report) => {
  selectedReport.value = report
  rowData.value = {}
  report.definition.columns.forEach(c => rowData.value[c.key] = '')
}

const submitData = async () => {
  try {
    await api.post(`/reports/${selectedReport.value.id}/add_rows/`, {
      rows: [rowData.value]
    })
    alert('Данные успешно добавлены!')
    selectedReport.value = null
  } catch (err) {
    alert('Ошибка сохранения: ' + JSON.stringify(err.response?.data || err.message))
  }
}

const openExportModal = (report, format) => {
  exportParams.value = {
    reportId: report.id,
    format: format,
    email: ''
  }
  showExportModal.value = true
}

const confirmExport = async () => {
  try {
    await api.post(`/reports/${exportParams.value.reportId}/export_async/`, {
      format: exportParams.value.format,
      email: exportParams.value.email || null
    })
    showExportModal.value = false
    alert(exportParams.value.email ? `Задание отправлено! Письмо придет на ${exportParams.value.email}` : 'Задание отправлено в очередь!')
    setTimeout(fetchGeneratedFiles, 2000)
  } catch (err) {
    alert('Ошибка генерации: ' + JSON.stringify(err.response?.data || err.message))
  }
}

onMounted(() => {
  fetchReports()
  fetchGeneratedFiles()
})
</script>