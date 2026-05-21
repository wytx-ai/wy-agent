<template>
  <div class="section">
    <h3 class="section-title">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="12" r="10"></circle>
        <path d="M8 14s1.5 2 4 2 4-2 4-2"></path>
        <line x1="9" y1="9" x2="9.01" y2="9"></line>
        <line x1="15" y1="9" x2="15.01" y2="9"></line>
      </svg>
      基本信息
    </h3>

    <div class="form-group">
      <label class="form-label">智能体名称 <span class="required">*</span></label>
      <input
        :value="modelValue.name"
        @input="$emit('update:modelValue', { ...modelValue, name: $event.target.value })"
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
          :class="{ active: modelValue.icon === emoji }"
          @click="$emit('update:modelValue', { ...modelValue, icon: emoji })"
          type="button"
        >
          {{ emoji }}
        </button>
        <input
          :value="modelValue.icon"
          @input="$emit('update:modelValue', { ...modelValue, icon: $event.target.value })"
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
        :value="modelValue.description"
        @input="$emit('update:modelValue', { ...modelValue, description: $event.target.value })"
        class="form-textarea"
        placeholder="描述一下这个智能体的功能..."
        rows="3"
        maxlength="200"
      ></textarea>
      <div class="form-hint">{{ (modelValue.description || '').length }}/200</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: Object, required: true }
})

defineEmits(['update:modelValue'])

const emojiOptions = ['🤖', '🧬', '📊', '💡', '🎯', '🔬', '📝', '🌟']
</script>

<style scoped>
.section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}

.section-title svg {
  color: var(--primary);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.required {
  color: var(--danger);
}

.form-input,
.form-textarea {
  padding: 10px 14px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  font-size: 14px;
  font-family: var(--font-sans);
  color: var(--text-primary);
  background: var(--bg-surface);
  transition: all 150ms ease;
  outline: none;
}

.form-input:focus,
.form-textarea:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.08);
}

.form-textarea {
  resize: vertical;
  min-height: 72px;
}

.form-hint {
  font-size: 12px;
  color: var(--text-tertiary);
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
  border: 1px solid var(--border-default);
  background: var(--bg-muted);
  border-radius: var(--radius-sm);
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 150ms ease;
}

.icon-option:hover {
  border-color: var(--primary);
  transform: scale(1.1);
}

.icon-option.active {
  border-color: var(--primary);
  background: rgba(124, 58, 237, 0.08);
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}

.icon-custom-input {
  width: 60px;
  height: 36px;
  padding: 4px 8px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  font-size: 16px;
  text-align: center;
  background: var(--bg-muted);
  color: var(--text-primary);
  outline: none;
}

.icon-custom-input:focus {
  border-color: var(--primary);
}
</style>
