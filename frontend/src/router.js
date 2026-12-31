import { createRouter, createWebHistory } from 'vue-router'
import Inbox from './pages/Inbox.vue'

// One route, so the inbox stays mounted while the open chat changes.
const routes = [
  { path: '/:account?/:number?', name: 'Inbox', component: Inbox },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export default createRouter({
  history: createWebHistory('/ti-whatsapp'),
  routes,
})
