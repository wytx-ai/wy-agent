<template>
  <div v-if="show" class="prompt-modal-overlay">
    <div class="prompt-modal-container" @click.stop>
      <div class="prompt-modal-header">
        <h2 class="prompt-modal-title">提示词管理</h2>
        <button class="prompt-modal-close" @click="$emit('close')">×</button>
      </div>
      <div class="prompt-tabs-nav">
        <button class="prompt-tab-btn" :class="{ active: promptModalTab === 'system' }" @click="$emit('update:prompt-modal-tab', 'system')">系统提示词</button>
        <button v-if="isAdmin" class="prompt-tab-btn" :class="{ active: promptModalTab === 'user' }" @click="$emit('update:prompt-modal-tab', 'user')">用户提示词</button>
        <button v-if="!isAdmin" class="prompt-tab-btn" :class="{ active: promptModalTab === 'my' }" @click="$emit('update:prompt-modal-tab', 'my')">我的提示词</button>
      </div>
      <div class="prompt-modal-body">
        <!-- Admin: System prompts list -->
        <div v-if="isAdmin && promptModalTab === 'system' && promptModalMode === 'view'" class="prompt-content">
          <div class="prompt-list-header"><button class="btn btn-primary" @click="$emit('create-system-prompt')">+ 创建系统提示词</button></div>
          <div v-if="systemPrompts.length === 0" class="prompt-empty">暂无系统提示词</div>
          <draggable v-else v-model="localSystemPrompts" class="prompt-items" item-key="id" @end="$emit('reorder-system-prompts')" handle=".drag-handle" animation="200">
            <template #item="{element: prompt}">
              <div class="prompt-card">
                <div class="prompt-card-header">
                  <div class="prompt-card-title">
                    <svg class="drag-handle" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="cursor: move;"><line x1="9" y1="5" x2="9" y2="19"></line><line x1="15" y1="5" x2="15" y2="19"></line></svg>
                    <h4>{{ prompt.name }}</h4>
                    <span v-if="prompt.is_default" class="badge badge-default">默认</span>
                  </div>
                  <div class="prompt-card-actions">
                    <label class="toggle-switch"><input type="checkbox" :checked="prompt.is_active" @change="$emit('toggle-system-prompt-active', prompt.id, !prompt.is_active)" /><span class="toggle-slider"></span><span class="toggle-label">{{ prompt.is_active ? '已启用' : '已禁用' }}</span></label>
                  </div>
                </div>
                <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                <div class="prompt-card-footer">
                  <button class="btn btn-sm btn-primary" @click="$emit('edit-system-prompt', prompt)">编辑</button>
                  <button v-if="!prompt.is_default && prompt.is_active" class="btn btn-sm" @click="$emit('set-default-system-prompt', prompt.id)">设为默认</button>
                  <button class="btn btn-sm btn-danger" @click="$emit('delete-system-prompt', prompt.id)">删除</button>
                </div>
              </div>
            </template>
          </draggable>
        </div>

        <!-- Admin: User prompts (read-only) -->
        <div v-if="isAdmin && promptModalTab === 'user' && promptModalMode === 'view'" class="prompt-content">
          <div v-if="allUserPrompts.length === 0" class="prompt-empty">暂无用户提示词</div>
          <div v-else class="prompt-items">
            <div v-for="prompt in allUserPrompts" :key="`user-${prompt.id}`" class="prompt-card readonly">
              <div class="prompt-card-header"><div class="prompt-card-title"><h4>{{ prompt.name }}</h4><span class="badge badge-user">{{ prompt.full_name || prompt.username || '未知' }}</span></div></div>
              <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
              <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
              <div class="prompt-card-footer"><button class="btn btn-sm btn-view" @click="$emit('view-user-prompt-detail', prompt)">查看详情</button><button class="btn btn-sm btn-primary" @click="$emit('convert-user-prompt-to-system', prompt)">转为系统</button></div>
            </div>
          </div>
        </div>

        <!-- Non-admin: System prompts (read-only) + My prompts -->
        <div v-if="!isAdmin" class="prompt-content">
          <div v-if="promptModalMode === 'view' && promptModalTab === 'system'" class="prompt-section">
            <div v-if="systemPrompts.length === 0" class="prompt-empty">暂无系统提示词</div>
            <div v-else class="prompt-items">
              <div v-for="prompt in systemPrompts" :key="`sys-${prompt.id}`" class="prompt-card readonly">
                <div class="prompt-card-header"><div class="prompt-card-title"><h4>{{ prompt.name }}</h4><span v-if="prompt.is_default" class="badge badge-default">默认</span></div></div>
                <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                <div class="prompt-card-footer"><button class="btn btn-sm btn-view" @click="$emit('view-system-prompt-detail', prompt)">查看详情</button></div>
              </div>
            </div>
          </div>
          <div v-if="promptModalMode === 'view' && promptModalTab === 'my'" class="prompt-section">
            <div class="section-header"><button class="btn btn-primary" @click="$emit('create-my-prompt')">+ 创建个人提示词</button></div>
            <div v-if="myPrompts.length === 0" class="prompt-empty">暂无个人提示词</div>
            <div v-else class="prompt-items">
              <div v-for="prompt in myPrompts" :key="`my-${prompt.id}`" class="prompt-card">
                <div class="prompt-card-header"><div class="prompt-card-title"><h4>{{ prompt.name }}</h4></div></div>
                <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                <div class="prompt-card-footer"><button class="btn btn-sm btn-primary" @click="$emit('edit-my-prompt', prompt)">编辑</button><button class="btn btn-sm btn-danger" @click="$emit('delete-my-prompt', prompt.id)">删除</button></div>
              </div>
            </div>
          </div>
        </div>

        <!-- Create/Edit system prompt form (admin) -->
        <div v-if="isAdmin && promptModalTab === 'system' && (promptModalMode === 'create' || promptModalMode === 'edit')" class="prompt-editor">
          <div class="prompt-form-title">{{ promptModalMode === 'create' ? '创建系统提示词' : '编辑系统提示词' }}</div>
          <div class="prompt-form-group"><label>提示词名称 <span class="required">*</span></label><input type="text" :value="promptForm.name" @input="updatePromptForm('name', $event.target.value)" placeholder="请输入提示词名称" /></div>
          <div class="prompt-form-group"><label>提示词描述</label><input type="text" :value="promptForm.description" @input="updatePromptForm('description', $event.target.value)" placeholder="简要描述（可选）" /></div>
          <div class="prompt-form-group"><label>提示词内容 <span class="required">*</span></label><textarea :value="promptForm.content" @input="updatePromptForm('content', $event.target.value)" class="prompt-content-editor" placeholder="请输入提示词内容..." rows="6"></textarea><div class="prompt-char-count">{{ promptForm.content?.length || 0 }} 字符</div></div>
          <div class="prompt-form-group"><label class="checkbox-label"><input type="checkbox" :checked="promptForm.is_active" @change="updatePromptForm('is_active', $event.target.checked)" /><span>启用此提示词</span></label></div>
          <div class="prompt-form-actions"><button class="btn btn-secondary" @click="$emit('update:prompt-modal-mode', 'view')">取消</button><button class="btn btn-primary" @click="$emit('save-system-prompt')">{{ promptModalMode === 'create' ? '创建' : '保存' }}</button></div>
        </div>

        <!-- Prompt detail view -->
        <div v-if="promptModalMode === 'systemDetail' && viewedSystemPrompt" class="prompt-editor">
          <div class="prompt-form-title">{{ viewedSystemPrompt.user_id ? '用户提示词详情' : '系统提示词详情' }}</div>
          <div class="prompt-form-group" v-if="viewedSystemPrompt.user_id"><label>创建用户</label><div class="prompt-detail-field">{{ viewedSystemPrompt.full_name || viewedSystemPrompt.username || '未知' }}<span class="badge badge-user" style="margin-left: 8px;">用户提示词</span></div></div>
          <div class="prompt-form-group"><label>提示词名称</label><div class="prompt-detail-field">{{ viewedSystemPrompt.name }}</div></div>
          <div class="prompt-form-group" v-if="viewedSystemPrompt.description"><label>提示词描述</label><div class="prompt-detail-field">{{ viewedSystemPrompt.description }}</div></div>
          <div class="prompt-form-group"><label>提示词内容</label><div class="prompt-detail-content">{{ viewedSystemPrompt.content }}</div></div>
          <div class="prompt-form-actions"><button class="btn btn-secondary" @click="$emit('close-system-prompt-detail')">关闭</button></div>
        </div>

        <!-- Create/Edit personal prompt form -->
        <div v-if="!isAdmin && promptModalTab === 'my' && (promptModalMode === 'create' || promptModalMode === 'edit')" class="prompt-editor">
          <div class="prompt-form-title">{{ promptModalMode === 'create' ? '创建个人提示词' : '编辑个人提示词' }}</div>
          <div class="prompt-form-group"><label>提示词名称 <span class="required">*</span></label><input type="text" :value="promptForm.name" @input="updatePromptForm('name', $event.target.value)" placeholder="请输入提示词名称" /></div>
          <div class="prompt-form-group"><label>提示词描述</label><input type="text" :value="promptForm.description" @input="updatePromptForm('description', $event.target.value)" placeholder="简要描述（可选）" /></div>
          <div class="prompt-form-group"><label>提示词内容 <span class="required">*</span></label><textarea :value="promptForm.content" @input="updatePromptForm('content', $event.target.value)" class="prompt-content-editor" placeholder="请输入提示词内容..." rows="6"></textarea><div class="prompt-char-count">{{ promptForm.content?.length || 0 }} 字符</div></div>
          <div class="prompt-form-actions"><button class="btn btn-secondary" @click="$emit('update:prompt-modal-mode', 'view')">取消</button><button class="btn btn-primary" @click="$emit('save-my-prompt')">{{ promptModalMode === 'create' ? '创建' : '保存' }}</button></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import draggable from 'vuedraggable'

const props = defineProps({
  show: { type: Boolean, default: false },
  isAdmin: { type: Boolean, default: false },
  promptModalTab: { type: String, default: 'system' },
  promptModalMode: { type: String, default: 'view' },
  systemPrompts: { type: Array, default: () => [] },
  myPrompts: { type: Array, default: () => [] },
  allUserPrompts: { type: Array, default: () => [] },
  promptForm: { type: Object, default: () => ({}) },
  viewedSystemPrompt: { type: Object, default: null }
})

const emit = defineEmits([
  'close', 'update:prompt-modal-tab', 'update:prompt-modal-mode',
  'create-system-prompt', 'edit-system-prompt', 'save-system-prompt',
  'delete-system-prompt', 'set-default-system-prompt',
  'toggle-system-prompt-active', 'reorder-system-prompts',
  'create-my-prompt', 'edit-my-prompt', 'save-my-prompt', 'delete-my-prompt',
  'view-system-prompt-detail', 'view-user-prompt-detail',
  'close-system-prompt-detail', 'convert-user-prompt-to-system',
  'update:prompt-form'
])

// Create a local mutable copy for draggable
const localSystemPrompts = computed({
  get: () => props.systemPrompts,
  set: (val) => { /* draggable handles this internally */ }
})

const updatePromptForm = (field, value) => {
  emit('update:prompt-form', { ...props.promptForm, [field]: value })
}
</script>
