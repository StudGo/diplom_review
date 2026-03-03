import { createRouter, createWebHistory } from 'vue-router'
import Login from './views/Login.vue'
import Participants from './views/Participants.vue'
import Reports from './views/Reports.vue'
import ReportData from './views/ReportData.vue'
import Schedules from './views/Schedules.vue'
import Trash from './views/Trash.vue'
import Audit from './views/Audit.vue'

const routes = [
  { path: '/', redirect: '/participants' },
  { path: '/login', component: Login, name: 'Login' },
  { path: '/participants', component: Participants, name: 'Participants', meta: { requiresAuth: true } },
  { path: '/reports', component: Reports, name: 'Reports', meta: { requiresAuth: true } },
  { path: '/reports/:id/data', component: ReportData, name: 'ReportData', meta: { requiresAuth: true }, props: true },
  { path: '/schedules', component: Schedules, name: 'Schedules', meta: { requiresAuth: true } },
  { path: '/trash', component: Trash, name: 'Trash', meta: { requiresAuth: true } },
  { path: '/audit', component: Audit, name: 'Audit', meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const isAuthenticated = !!localStorage.getItem('token')
  if (to.meta.requiresAuth && !isAuthenticated) {
    next({ name: 'Login' })
  } else if (to.name === 'Login' && isAuthenticated) {
    next({ name: 'Participants' })
  } else {
    next()
  }
})

export default router