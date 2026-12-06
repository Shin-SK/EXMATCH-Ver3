// src/stores/useUnread.js
import { defineStore } from 'pinia'
import { fetchChatUnreadMap, readChatThread } from '@/api'

let timerId = null
let activeIntervalMs = 8000
let visibilityListener = null

function clearTimer() {
  if (timerId !== null) {
    clearInterval(timerId)
    timerId = null
  }
}

function detachVisibilityListener() {
  if (visibilityListener && typeof document !== 'undefined') {
    document.removeEventListener('visibilitychange', visibilityListener)
    visibilityListener = null
  }
}

export const useUnread = defineStore('unread', {
  state: () => ({
    count: 0,           // 全チャット未読合計
    map: {},            // { sender_id: 未読数 }
    polling: false,
    _refreshing: false, // refresh 同時実行ガード
    lastFetchedAt: 0,
  }),
  actions: {
    async refresh({ force = false } = {}) {
      if (this._refreshing) return
      if (!localStorage.getItem('token')) return
      if (!force && typeof document !== 'undefined' && document.hidden) return
      this._refreshing = true
      try {
        const d = await fetchChatUnreadMap()
        this.count = d?.count | 0
        this.map = d?.by_sender || {}
        this.lastFetchedAt = Date.now()
      } catch {
        // 一時的な通信エラー時は既存値を維持
      } finally {
        this._refreshing = false
      }
    },

    _scheduleInterval() {
      clearTimer()
      if (!this.polling) return
      if (typeof document !== 'undefined' && document.hidden) return
      timerId = setInterval(() => {
        this.refresh()
      }, activeIntervalMs)
    },

    startPolling(ms = 8000) {
      activeIntervalMs = ms
      if (this.polling) {
        // 既にポーリング中なら重複タイマーを作らず、タブ表示中のみ必要時に再同期
        if (timerId === null && (typeof document === 'undefined' || !document.hidden)) {
          this._scheduleInterval()
        }
        return
      }
      this.polling = true

      if (typeof document !== 'undefined') {
        detachVisibilityListener()
        visibilityListener = () => {
          if (!this.polling) return
          if (document.hidden) {
            clearTimer()
          } else {
            this.refresh({ force: true })
            this._scheduleInterval()
          }
        }
        document.addEventListener('visibilitychange', visibilityListener)
      }

      if (typeof document === 'undefined' || !document.hidden) {
        if (Date.now() - this.lastFetchedAt > 1500) {
          this.refresh({ force: true })
        }
        this._scheduleInterval()
      }
    },

    stopPolling() {
      clearTimer()
      detachVisibilityListener()
      this.polling = false
    },

    async readThread(userId) {
      try {
        await readChatThread(userId)
      } catch (e) {
        console.error('[useUnread] readThread failed', e)
        return
      }
      const n = this.map?.[userId] || 0
      if (n) {
        this.count = Math.max(0, this.count - n)
        this.map = { ...this.map, [userId]: 0 }
      }
    },

    of(userId) {
      return this.map?.[userId] || 0
    },
  },
})
