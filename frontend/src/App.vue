<template>
  <div class="min-h-screen flex flex-col bg-gray-50">
    <nav v-if="isAuthenticated" class="bg-blue-800 text-white shadow-lg">
      <div class="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
        <div class="font-bold text-xl tracking-wider">HELPREG PORTAL</div>
        <div class="space-x-6 flex items-center">
          <router-link to="/participants" class="hover:text-blue-200 transition" active-class="text-blue-200 border-b-2 border-blue-200 pb-1">Реестр</router-link>
          <router-link to="/reports" class="hover:text-blue-200 transition" active-class="text-blue-200 border-b-2 border-blue-200 pb-1">Отчеты</router-link>
          <router-link to="/schedules" class="hover:text-blue-200 transition" active-class="text-blue-200 border-b-2 border-blue-200 pb-1">Планировщик</router-link>
          <router-link to="/trash" class="hover:text-blue-200 transition" active-class="text-blue-200 border-b-2 border-blue-200 pb-1">Корзина</router-link>
          <router-link to="/audit" class="hover:text-blue-200 transition" active-class="text-blue-200 border-b-2 border-blue-200 pb-1">Аудит</router-link>
          <button @click="logout" class="bg-red-600 hover:bg-red-700 px-4 py-2 rounded text-sm font-medium transition ml-4">Выйти</button>
        </div>
      </div>
    </nav>
    <main class="flex-grow max-w-7xl mx-auto w-full p-6">
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

const isAuthenticated = computed(() => !!localStorage.getItem('token') && route.name !== 'Login')

const logout = () => {
  localStorage.removeItem('token')
  router.push('/login')
}
</script>