<template>
  <div class="section">
    <h3 class="section-title">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
        <polyline points="14 2 14 8 20 8"></polyline>
        <line x1="16" y1="13" x2="8" y2="13"></line>
        <line x1="16" y1="17" x2="8" y2="17"></line>
        <polyline points="10 9 9 9 8 9"></polyline>
      </svg>
      系统提示词
    </h3>

    <textarea
      :value="modelValue"
      @input="$emit('update:modelValue', $event.target.value)"
      class="prompt-editor"
      placeholder="编写系统提示词，定义智能体的行为和能力...&#10;&#10;例如：&#10;你是一个专业的数据分析师，擅长处理和分析各类数据..."
      rows="10"
    ></textarea>
    <div class="prompt-footer">
      <span class="char-count" :class="{ warn: (modelValue || '').length > 4000 }">
        {{ (modelValue || '').length }} 字符
      </span>
      <span class="prompt-tip">好的提示词应该清晰定义角色、能力和行为规范</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: String, default: '' }
})

defineEmits(['update:modelValue'])
</script>

<style scoped>
.section {
  display: flex;
  flex-direction: column;
  gap: 12px;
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

/* Custom editor */
.prompt-editor {
  width: 100%;
  min-height: 200px;
  padding: 14px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  font-size: 14px;
  font-family: var(--font-sans);
  color: var(--text-primary);
  background: var(--bg-surface);
  outline: none;
  resize: vertical;
  line-height: 1.6;
  transition: border-color 150ms ease, box-shadow 150ms ease;
}

.prompt-editor:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.08);
}

.prompt-editor::placeholder {
  color: var(--text-tertiary);
}

.prompt-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.char-count {
  font-size: 12px;
  color: var(--text-tertiary);
}

.char-count.warn {
  color: var(--warning);
}

.prompt-tip {
  font-size: 12px;
  color: var(--text-tertiary);
  font-style: italic;
}
</style>
