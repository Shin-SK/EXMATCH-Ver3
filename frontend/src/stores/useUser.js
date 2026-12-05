// src/stores/useUser.js
import { defineStore } from 'pinia'
import { api } from '@/api'
import {
  getUnlockState,
  resolveIdentifyStatus,
  resolveIsVerified,
} from '@/utils/unlockStage'

export const useUser = defineStore('user', {
  state: () => ({
    me: null,
    loading: false,
    error: '',
  }),
  getters: {
    isVerified: (state) => resolveIsVerified(state.me),
    identifyStatus: (state) => resolveIdentifyStatus(state.me),
    unlockState: (state) => getUnlockState(state.me),
  },
  actions: {
    setMe(data) {
      this.me = data && typeof data === 'object' ? { ...data } : null
    },
    mergeMe(patch) {
      if (!patch || typeof patch !== 'object') return
      this.me = this.me ? { ...this.me, ...patch } : { ...patch }
    },
    async fetchMe() {
      const token = localStorage.getItem('token')
      this.loading = true
      this.error = ''
      try {
        const { data } = await api.get('me/')
        if (token === localStorage.getItem('token')) {
          this.me = data
        }
        return data
      } catch (e) {
        if (token === localStorage.getItem('token')) {
          this.error = e?.response?.data?.detail || '読み込みに失敗しました'
        }
        throw e
      } finally {
        if (token === localStorage.getItem('token')) {
          this.loading = false
        }
      }
    },
    async patchMe(payload) {
      const token = localStorage.getItem('token')
      const { data } = await api.patch('me/', payload)
      if (token === localStorage.getItem('token')) {
        this.me = data
      }
      return data
    },
    clear() {
      this.$reset()
    },
  },
})
