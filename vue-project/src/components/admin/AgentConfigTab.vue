<template>
  <div class="agent-config-tab">
    <!-- Header with edit/save buttons -->
    <div class="mcp-action-group" style="margin-bottom: 16px; justify-content: flex-end;">
      <template v-if="configModalMode === 'view'">
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('enter-edit')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>
          编辑配置
        </button>
      </template>
      <template v-else>
        <button class="mcp-action-btn" @click="$emit('cancel-edit')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save')">保存</button>
      </template>
    </div>

    <!-- Loading -->
    <div v-if="loading" style="text-align: center; padding: 40px; color: var(--text-tertiary);">
      加载中...
    </div>

    <!-- Config groups -->
    <template v-else>
      <div v-if="groupedConfigs.length === 0" class="config-empty">
        <div class="config-empty-title">暂无 Agent 配置</div>
        <div class="config-empty-desc">请先确认后端服务已连接数据库，并已完成配置表初始化。</div>
      </div>
      <div v-for="group in groupedConfigs" :key="group.category" class="config-group">
        <div class="config-group-header">
          <h3 class="config-group-title">{{ group.label }}</h3>
          <button
            v-if="group.category === 'llm'"
            class="mcp-action-btn mcp-btn-test"
            :disabled="testLlmStatus === 'testing'"
            @click="$emit('test-llm')"
          >
            <svg v-if="testLlmStatus !== 'testing'" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
            <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin-icon"><circle cx="12" cy="12" r="10"></circle><path d="M12 6v6l4 2"></path></svg>
            {{ testLlmStatus === 'testing' ? '测试中...' : '测试大模型连接' }}
          </button>
        </div>
        <!-- LLM test result -->
        <div
          v-if="group.category === 'llm' && testLlmStatus !== 'idle'"
          class="mcp-test-status"
          :class="{
            'mcp-test-connected': testLlmStatus === 'success',
            'mcp-test-error': testLlmStatus === 'error',
            'mcp-test-connecting': testLlmStatus === 'testing'
          }"
        >
          {{ testLlmStatus === 'testing' ? '正在测试大模型连接...' : testLlmMessage }}
        </div>
        <table class="mcp-table">
          <thead>
            <tr>
              <th style="width: 180px;">配置项</th>
              <th>值</th>
              <th style="width: 260px;">说明</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in group.items" :key="item.key">
              <td>
                <span class="config-label">{{ item.label }}</span>
                <span class="config-key">{{ item.key }}</span>
              </td>
              <td>
                <!-- View mode -->
                <template v-if="configModalMode === 'view'">
                  <span v-if="item.key.includes('api_key')" class="config-value config-masked">
                    {{ maskValue(item.value) }}
                  </span>
                  <span v-else-if="item.value_type === 'bool'" class="config-value">
                    <span :class="['mcp-status-badge', item.value === 'true' ? 'mcp-status-active' : 'mcp-status-inactive']">
                      {{ item.value === 'true' ? '是' : '否' }}
                    </span>
                  </span>
                  <span v-else class="config-value">{{ item.value }}</span>
                </template>
                <!-- Edit mode -->
                <template v-else>
                  <select
                    v-if="item.value_type === 'bool'"
                    class="mcp-form-input"
                    :value="editValues[item.key]"
                    @change="$emit('update:edit-values', { ...editValues, [item.key]: $event.target.value })"
                  >
                    <option value="true">是</option>
                    <option value="false">否</option>
                  </select>
                  <input
                    v-else-if="item.value_type === 'int'"
                    type="number"
                    class="mcp-form-input"
                    :value="editValues[item.key]"
                    @input="$emit('update:edit-values', { ...editValues, [item.key]: $event.target.value })"
                  />
                  <input
                    v-else-if="item.key.includes('api_key')"
                    type="password"
                    class="mcp-form-input"
                    :value="editValues[item.key]"
                    @input="$emit('update:edit-values', { ...editValues, [item.key]: $event.target.value })"
                  />
                  <input
                    v-else
                    type="text"
                    class="mcp-form-input"
                    :value="editValues[item.key]"
                    @input="$emit('update:edit-values', { ...editValues, [item.key]: $event.target.value })"
                  />
                </template>
              </td>
              <td class="config-desc">{{ item.description }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  configModalMode: { type: String, default: 'view' },
  configs: { type: Array, default: () => [] },
  editValues: { type: Object, default: () => ({}) },
  loading: { type: Boolean, default: false },
  testLlmStatus: { type: String, default: 'idle' },
  testLlmMessage: { type: String, default: '' }
})

defineEmits(['enter-edit', 'cancel-edit', 'save', 'update:edit-values', 'test-llm'])

const categoryLabels = {
  platform: '平台信息',
  llm: 'LLM 模型配置',
  memory: '记忆配置',
  plan: '计划模块配置',
  compression: '压缩配置',
  react: '推理循环配置'
}

const groupedConfigs = computed(() => {
  const groups = {}
  for (const item of props.configs) {
    const cat = item.category || 'general'
    if (!groups[cat]) {
      groups[cat] = { category: cat, label: categoryLabels[cat] || cat, items: [] }
    }
    groups[cat].items.push(item)
  }
  // 按固定顺序返回
  const order = ['platform', 'llm', 'memory', 'plan', 'compression', 'react']
  return order
    .filter(k => groups[k])
    .map(k => groups[k])
    .concat(Object.keys(groups).filter(k => !order.includes(k)).map(k => groups[k]))
})

const maskValue = (val) => {
  if (!val || val.length <= 8) return '****'
  return val.substring(0, 4) + '****' + val.substring(val.length - 4)
}
</script>

<style scoped>
.config-group {
  margin-bottom: 24px;
}

.config-empty {
  padding: 48px 20px;
  text-align: center;
  color: var(--text-tertiary);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-lg);
  background: var(--bg-muted);
}

.config-empty-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.config-empty-desc {
  font-size: 13px;
}

.config-group-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-light);
}

.config-group-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.mcp-btn-test {
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
.spin-icon {
  animation: spin 1s linear infinite;
}

.config-label {
  display: block;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 13px;
}

.config-key {
  display: block;
  font-size: 11px;
  color: var(--text-tertiary);
  font-family: monospace;
  margin-top: 2px;
}

.config-value {
  font-size: 13px;
  color: var(--text-primary);
  word-break: break-all;
}

.config-masked {
  font-family: monospace;
  color: var(--text-tertiary);
}

.config-desc {
  font-size: 12px;
  color: var(--text-tertiary);
  line-height: 1.4;
}

.mcp-form-input {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--border-medium);
  border-radius: 6px;
  font-size: 13px;
  background: var(--bg-surface);
  color: var(--text-primary);
  box-sizing: border-box;
}

.mcp-form-input:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(var(--primary-rgb, 99, 102, 241), 0.15);
}
</style>
