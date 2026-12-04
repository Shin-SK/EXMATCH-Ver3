import { defineStore } from 'pinia'
import { api } from '@/api'
import { useProfiles } from '@/stores/useProfiles'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'

const KEY = 'token'

export const useAuth = defineStore('auth', {
  state: () => ({ token: localStorage.getItem(KEY) || '' }),
  getters: { isAuthed: state => Boolean(state.token) },
  actions: {
    setToken(token) {
      const nextToken = token || ''
      if (this.token !== nextToken) {
        useUser().clear()
        useProfiles().clear()
        const unread = useUnread()
        unread.stopPolling()
        unread.$reset()
      }
      this.token = nextToken
      if (nextToken) localStorage.setItem(KEY, nextToken)
      else localStorage.removeItem(KEY)
    },
    async login(username, password) {
      const { data } = await api.post('auth/login/', { username, password })
      this.setToken(data.key)
    },
    async logout() {
      try {
        await api.post('auth/logout/')
      } finally {
        this.setToken('')
      }
    },
    initFromStorage() {
      this.setToken(localStorage.getItem(KEY))
    },
  },
})
