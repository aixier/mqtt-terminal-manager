import MqttDetailMonitor from '../views/MqttDetailMonitor.vue';
import TaskStatusBlock from './TaskStatusBlock.vue';

export default {
  install(app) {
    // 注册组件
    app.component('MqttDetailMonitor', MqttDetailMonitor);
    app.component('TaskStatusBlock', TaskStatusBlock);
  }
};

export { MqttDetailMonitor, TaskStatusBlock }; 