import { createApp } from 'vue'
import { createPinia } from 'pinia'
import Vant from 'vant'
import 'vant/lib/index.css'
import App from './App.vue'
import router from './router'
import { applyTheme, initialDark } from './stores/ui'

// 挂载前先应用主题，避免暗色模式下闪白
applyTheme(initialDark())

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(Vant)
app.mount('#app')
