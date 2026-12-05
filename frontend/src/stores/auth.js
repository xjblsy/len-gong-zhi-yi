import { defineStore } from 'pinia'
import { api } from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),
  getters: {
    isLoggedIn: (s) => !!s.token
  },
  actions: {
    async login(username, password) {
      const data = await api('/auth/login', { method: 'POST', body: { username, password } })
      this.setAuth(data)
    },
    async register(fd) {
      const data = await api('/auth/register', { method: 'POST', form: fd })
      this.setAuth(data)
    },
    setAuth(data) {
      this.token = data.token
      this.user = data.user
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(data.user))
    },
    async refreshMe() {
      this.user = await api('/auth/me')
      localStorage.setItem('user', JSON.stringify(this.user))
    },
    async logout() {
      try {
        await api('/auth/logout', { method: 'POST' })
      } catch (e) {
        /* 忽略登出失败 */
      }
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
