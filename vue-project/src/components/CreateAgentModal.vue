<template>
  <Modal
    :show="show"
    :title="editMode ? '编辑智能体' : '创建我的智能体'"
    icon="🤖"
    :show-cancel="true"
    :confirm-text="editMode ? '保存' : '创建'"
    cancel-text="取消"
    @update:show="$emit('update:show', $event)"
    @confirm="handleSubmit"
    @cancel="$emit('update:show', false)"
  >
    <template #custom>
      <div class="create-agent-form">
        <div class="form-group">
          <label class="form-label">智能体名称 <span class="required">*</span></label>
          <input
            v-model="form.name"
            type="text"
            class="form-input"
            placeholder="给你的智能体起个名字"
            maxlength="50"
          />
        </div>
        <div class="form-group">
          <label class="form-label">图标</label>
          <div class="icon-picker">
            <button
              v-for="emoji in emojiOptions"
              :key="emoji"
              class="icon-option"
              :class="{ active: form.icon === emoji }"
              @click="form.icon = emoji"
              type="button"
            >
              {{ emoji }}
            </button>
            <input
              v-model="form.icon"
              type="text"
              class="icon-custom-input"
              placeholder="自定义"
              maxlength="4"
            />
          </div>
        </div>
        <div class="form-group">
          <label class="form-label">描述</label>
          <textarea
            v-model="form.description"
            class="form-textarea"
            placeholder="描述一下这个智能体的功能..."
            rows="3"
            maxlength="200"
          ></textarea>
          <div class="form-hint">{{ (form.description || '').length }}/200</div>
        </div>
        <div v-if="availableMcpServers && availableMcpServers.length > 0" class="form-group">
          <label class="form-label">MCP 服务器</label>
          <div class="checkbox-list">
            <label v-for="server in availableMcpServers" :key="server.id" class="checkbox-item">
              <input type="checkbox" :value="server.id" v-model="form.mcp_server_ids" />
              <span class="checkbox-label">{{ server.name }}<span v-if="server.description" class="checkbox-desc">{{ server.description }}</span></span>
            </label>
          </div>
        </div>
        <div v-if="availableSkills && availableSkills.length > 0" class="form-group">
          <label class="form-label">技能</label>
          <div class="checkbox-list">
            <label v-for="skill in availableSkills" :key="skill.id" class="checkbox-item">
              <input type="checkbox" :value="skill.id" v-model="form.skill_ids" />
              <span class="checkbox-label">{{ skill.name }}<span v-if="skill.description" class="checkbox-desc">{{ skill.description }}</span></span>
            </label>
          </div>
        </div>
      </div>
    </template>
  </Modal>
</template>

<script setup>
import { reactive, watch } from 'vue'
import Modal from './Modal.vue'

const props = defineProps({
  show: { type: Boolean, default: false },
  editMode: { type: Boolean, default: false },
  initialData: { type: Object, default: null },
  availableMcpServers: { type: Array, default: () => [] },
  availableSkills: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:show', 'submit'])

const emojiOptions = ['🤖', '🧬', '📊', '💡', '🎯', '🔬', '📝', '🌟']

const form = reactive({
  name: '',
  icon: '🤖',
  description: '',
  mcp_server_ids: [],
  skill_ids: []
})

watch(() => props.show, (val) => {
  if (val && props.editMode && props.initialData) {
    form.name = props.initialData.name || ''
    form.icon = props.initialData.icon || '🤖'
    form.description = props.initialData.description || ''
    form.mcp_server_ids = (props.initialData.mcp_servers || []).map(s => s.id)
    form.skill_ids = (props.initialData.skills || []).map(s => s.id)
  } else if (val && !props.editMode) {
    form.name = ''
    form.icon = '🤖'
    form.description = ''
    form.mcp_server_ids = []
    form.skill_ids = []
  }
})

const handleSubmit = () => {
  if (!form.name.trim()) return
  emit('submit', { ...form })
}
</script>

<style scoped>
.create-agent-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary, #1a1a2e);
}

.required {
  color: var(--danger, #ef4444);
}

.form-input,
.form-textarea {
  padding: 10px 14px;
  border: 1px solid var(--border-default, #e5e5ed);
  border-radius: var(--radius-md, 10px);
  font-size: 14px;
  font-family: var(--font-sans, inherit);
  color: var(--text-primary, #1a1a2e);
  background: var(--bg-surface, #fff);
  transition: all 150ms ease;
  outline: none;
}

.form-input:focus,
.form-textarea:focus {
  border-color: var(--primary, #7c3aed);
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.08);
}

.form-textarea {
  resize: vertical;
  min-height: 72px;
}

.form-hint {
  font-size: 12px;
  color: var(--text-tertiary, #8e8ea0);
  text-align: right;
}

.icon-picker {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.icon-option {
  width: 36px;
  height: 36px;
  border: 1px solid var(--border-default, #e5e5ed);
  background: var(--bg-muted, #f4f4f8);
  border-radius: var(--radius-sm, 6px);
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 150ms ease;
}

.icon-option:hover {
  border-color: var(--primary, #7c3aed);
  transform: scale(1.1);
}

.icon-option.active {
  border-color: var(--primary, #7c3aed);
  background: rgba(124, 58, 237, 0.08);
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}

.icon-custom-input {
  width: 60px;
  height: 36px;
  padding: 4px 8px;
  border: 1px solid var(--border-default, #e5e5ed);
  border-radius: var(--radius-sm, 6px);
  font-size: 16px;
  text-align: center;
  background: var(--bg-muted, #f4f4f8);
  color: var(--text-primary, #1a1a2e);
  outline: none;
}

.icon-custom-input:focus {
  border-color: var(--primary, #7c3aed);
}

.checkbox-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 160px;
  overflow-y: auto;
  padding: 8px;
  border: 1px solid var(--border-default, #e5e5ed);
  border-radius: var(--radius-md, 10px);
  background: var(--bg-muted, #f4f4f8);
}

.checkbox-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  cursor: pointer;
  font-size: 13px;
  padding: 4px 0;
}

.checkbox-item input[type="checkbox"] {
  margin-top: 2px;
  accent-color: var(--primary, #7c3aed);
}

.checkbox-label {
  display: flex;
  flex-direction: column;
  gap: 2px;
  color: var(--text-primary, #1a1a2e);
}

.checkbox-desc {
  font-size: 12px;
  color: var(--text-tertiary, #8e8ea0);
}
</style>
