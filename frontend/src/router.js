import { createRouter, createWebHistory } from 'vue-router'

// 路由配置
const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  // 专门为Electron应用提供的路由 - 提前到更高优先级
  {
    path: '/tools/mqtt-monitor',
    name: 'ElectronMqttMonitor',
    component: () => import('./views/MqttMonitor.vue')
  },
  {
    path: '/tools/yanghao-monitor',
    name: 'YangHaoMonitor',
    component: () => import('./views/YangHaoMonitor.vue')
  },
  {
    path: '/tools/douyin-tracking-monitor',
    name: 'DouyinTrackingMonitor',
    component: () => import('./views/DouyinTrackingMonitor.vue')
  },
  {
    path: '/tools/douyin-publish-monitor',
    name: 'DouyinPublishMonitor',
    component: () => import('./views/DouyinPublishMonitor.vue')
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('./views/Login.vue')
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('./views/Dashboard.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard/overview'
      },
      {
        path: 'overview',
        name: 'Overview',
        component: () => import('./views/Overview.vue')
      },
      {
        path: 'queues',
        name: 'Queues',
        component: () => import('./views/Queues.vue')
      },
      {
        path: 'exchanges',
        name: 'Exchanges',
        component: () => import('./views/Exchanges.vue')
      },
      {
        path: 'bindings',
        name: 'Bindings',
        component: () => import('./views/Bindings.vue')
      },
      {
        path: 'messages',
        name: 'Messages',
        component: () => import('./views/Messages.vue')
      },
      {
        path: 'environment',
        name: 'Environment',
        component: () => import('./views/Environment.vue')
      },
      {
        path: 'topics',
        name: 'Topics',
        component: () => import('./views/Topics.vue')
      },
      {
        path: 'topics/:id',
        name: 'TopicMessages',
        component: () => import('./views/TopicMessages.vue')
      },
      {
        path: 'mqtt-monitor',
        name: 'MqttMonitor',
        component: () => import('./views/MqttMonitor.vue')
      },
      {
        path: 'topic-debugger',
        name: 'TopicDebugger',
        component: () => import('./views/TopicDebugger.vue')
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('./views/NotFound.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 导航守卫
router.beforeEach((to, from, next) => {
  console.log(`⬆️ 路由导航: 从 ${from.path} 到 ${to.path}`)
  
  // 检查URL参数
  const urlParams = new URLSearchParams(window.location.search);
  const toolId = urlParams.get('toolId');
  
  // 通用工具路由处理函数
  const handleToolRoute = (toolPath) => {
    console.log(`🔧 检测到工具请求: ${to.path}, 工具路径: ${toolPath}`);
    
    // 如果不在工具路径，重定向到正确路径
    if (!to.path.startsWith(toolPath)) {
      console.log(`⚠️ 工具不在正确路径，重定向到 ${toolPath}`);
      next({ path: toolPath, query: urlParams });
      return true;
    }
    return false;
  };
  
  // 特殊处理MQTT工具的路由请求
  if (toolId === 'mqtt-monitor' && handleToolRoute('/tools/mqtt-monitor')) {
    return;
  }
  
  // 特殊处理养号助手监控工具请求
  if (toolId === 'yanghao-monitor' && handleToolRoute('/tools/yanghao-monitor')) {
    return;
  }
  
  // 处理抖音数据监测工具请求
  if (toolId === 'douyin-data-tracking' && handleToolRoute('/tools/douyin-tracking-monitor')) {
    return;
  }
  
  // 检查是否需要认证
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)
  const token = localStorage.getItem('token')
  
  // 如果是Electron应用特定路由，直接通过
  if (to.path.startsWith('/tools/')) {
    console.log(`🔧 Electron专用路径: ${to.path}, 直接放行`)
    next()
    return
  }
  
  if (requiresAuth && !token) {
    console.log(`🔒 需要认证但未登录，重定向到登录页面`)
    next({ name: 'Login' })
  } else if (to.path === '/login' && token) {
    console.log(`🔑 已登录访问登录页，重定向到Dashboard`)
    next({ name: 'Dashboard' })
  } else {
    console.log(`✅ 正常导航到: ${to.path}`)
    next()
  }
})

// 导航完成后的钩子
router.afterEach((to, from) => {
  console.log(`✓ 导航完成: ${to.path}`)
})

export default router 