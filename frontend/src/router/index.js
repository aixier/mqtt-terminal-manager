import MqttMonitor from '../views/MqttMonitor.vue'
import YangHaoMonitor from '../views/YangHaoMonitor.vue'
import DouyinTrackingMonitor from '../views/DouyinTrackingMonitor.vue'
import DouyinPublishMonitor from '../views/DouyinPublishMonitor.vue'
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/mqtt-monitor',
    name: 'mqtt-monitor',
    component: MqttMonitor,
    meta: {
      title: 'MQTT消息监控'
    }
  },
  {
    path: '/yanghao-monitor',
    name: 'yanghao-monitor',
    component: YangHaoMonitor,
    meta: {
      title: '抖音养号助手监控'
    }
  },
  {
    path: '/douyin-tracking-monitor',
    name: 'douyin-tracking-monitor',
    component: DouyinTrackingMonitor,
    meta: {
      title: '抖音运营号数据监测任务看板'
    }
  },
  {
    path: '/douyin-publish-monitor',
    name: 'douyin-publish-monitor',
    component: DouyinPublishMonitor,
    meta: {
      title: '抖音发布任务监控'
    }
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router 