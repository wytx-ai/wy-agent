<template>
  <div class="section">
    <h3 class="section-title">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
      </svg>
      技能
    </h3>

    <div v-if="skills.length === 0" class="empty-hint">
      暂无可用技能
    </div>

    <div v-else class="checkbox-list">
      <label v-for="skill in skills" :key="skill.id" class="checkbox-item">
        <input
          type="checkbox"
          :value="skill.id"
          :checked="modelValue.includes(skill.id)"
          @change="toggleItem(skill.id)"
        />
        <span class="checkbox-label">
          {{ skill.name }}
          <span v-if="skill.description" class="checkbox-desc">{{ skill.description }}</span>
        </span>
      </label>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  skills: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:modelValue'])

const toggleItem = (id) => {
  const newVal = props.modelValue.includes(id)
    ? props.modelValue.filter(v => v !== id)
    : [...props.modelValue, id]
  emit('update:modelValue', newVal)
}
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

.empty-hint {
  font-size: 13px;
  color: var(--text-tertiary);
  padding: 12px;
  text-align: center;
  background: var(--bg-muted);
  border-radius: var(--radius-md);
}

.checkbox-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-muted);
}

.checkbox-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  cursor: pointer;
  font-size: 13px;
  padding: 6px 4px;
  border-radius: var(--radius-sm);
  transition: background 150ms ease;
}

.checkbox-item:hover {
  background: var(--bg-surface);
}

.checkbox-item input[type="checkbox"] {
  margin-top: 2px;
  accent-color: var(--primary);
}

.checkbox-label {
  display: flex;
  flex-direction: column;
  gap: 2px;
  color: var(--text-primary);
}

.checkbox-desc {
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
