import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/login', component: () => import('./views/LoginView.vue') },
  { path: '/', component: () => import('./views/TimelineView.vue'), meta: { auth: true } },
  { path: '/publish', component: () => import('./views/PublishView.vue'), meta: { auth: true } },
  { path: '/rankings', component: () => import('./views/RankingsView.vue'), meta: { auth: true } },
  { path: '/reports', component: () => import('./views/ReportsView.vue'), meta: { auth: true } },
  { path: '/members', component: () => import('./views/MembersView.vue'), meta: { auth: true } },
  { path: '/members/:id', component: () => import('./views/MemberDetailView.vue'), meta: { auth: true } },
  { path: '/gallery', component: () => import('./views/PhotoGalleryView.vue'), meta: { auth: true } },
  { path: '/recycle', component: () => import('./views/RecycleBinView.vue'), meta: { auth: true } },
  { path: '/settings', component: () => import('./views/SettingsView.vue'), meta: { auth: true } }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  if (to.meta.auth && !token) return '/login'
  if (to.path === '/login' && token) return '/'
})

export default router
