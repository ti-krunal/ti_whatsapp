import './index.css'

import { createApp } from 'vue'
import { frappeRequest } from 'frappe-ui'
import App from './App.vue'
import router from './router'
import { initSocket } from './socket'

async function boot() {
  if (import.meta.env.DEV) {
    // the Vite dev server has no Jinja boot data: fetch it (developer mode only)
    const values = await frappeRequest({
      url: '/api/method/ti_whatsapp.www.ti_whatsapp.get_context_for_dev',
    })
    for (const key in values) window[key] = values[key]
  }
  const app = createApp(App)
  app.config.globalProperties.$socket = initSocket()
  app.use(router)
  app.mount('#app')
}

boot()
