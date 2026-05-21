import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { guest: true }
  },
  {
    path: '/',
    name: 'Chat',
    component: () => import('../views/ChatLayout.vue')
  },
  {
    path: '/marketplace',
    name: 'AgentMarketplace',
    component: () => import('../views/AgentMarketplace.vue')
  },
  {
    path: '/agent/create',
    name: 'AgentCreate',
    component: () => import('../views/AgentBuilder.vue')
  },
  {
    path: '/agent/:agentId/edit',
    name: 'AgentEdit',
    component: () => import('../views/AgentBuilder.vue')
  },
  {
    path: '/admin/settings',
    name: 'AdminSettings',
    component: () => import('../views/AgentMarketplace.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/settings/mcp',
    name: 'AdminSettingsMcp',
    component: () => import('../views/AgentMarketplace.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/settings/agents',
    name: 'AdminSettingsAgents',
    component: () => import('../views/AgentMarketplace.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/settings/skills',
    name: 'AdminSettingsSkills',
    component: () => import('../views/AgentMarketplace.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/settings/agent-config',
    name: 'AdminSettingsAgentConfig',
    component: () => import('../views/AgentMarketplace.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/monitor',
    name: 'AdminMonitor',
    component: () => import('../views/MonitorView.vue'),
    meta: { requiresAdmin: true }
  },
  {
    path: '/admin/user-management',
    name: 'AdminUserManagement',
    redirect: { name: 'AdminSettings' }
  },
  // Redirect old /chat routes to /
  {
    path: '/chat',
    redirect: '/'
  },
  {
    path: '/chat/:agentId',
    redirect: to => ({ path: '/', query: { agent: to.params.agentId } })
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

router.beforeEach((to) => {
  const token = localStorage.getItem('authToken')
  const role = localStorage.getItem('userRole')

  // Guest-only routes (login) — redirect to home chat
  if (to.meta.guest && token) {
    return { name: 'Chat' }
  }

  // Auth-required routes
  if (!to.meta.guest && !token) {
    return { name: 'Login' }
  }

  // Admin-only routes
  if (to.meta.requiresAdmin) {
    if (!token || role !== 'admin') {
      return { name: 'Chat' }
    }
  }
})

export default router
