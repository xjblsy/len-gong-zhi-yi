import { defineStore } from 'pinia'

const THEME_KEY = 'jys_theme'

export function applyTheme(dark) {
  document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light')
}

export function initialDark() {
  return localStorage.getItem(THEME_KEY) === 'dark'
}

export const useUIStore = defineStore('ui', {
  state: () => ({
    dark: initialDark()
  }),
  actions: {
    setDark(v) {
      this.dark = !!v
      localStorage.setItem(THEME_KEY, this.dark ? 'dark' : 'light')
      applyTheme(this.dark)
    },
    toggleDark() {
      this.setDark(!this.dark)
    }
  }
})
