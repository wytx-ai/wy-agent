<template>
  <Modal
    :show="show"
    @update:show="$emit('update:show', $event)"
    :title="feedbackType === 1 ? '点赞反馈' : '反馈问题'"
    :icon="feedbackType === 1 ? '👍' : '💬'"
    :show-cancel="true"
    confirm-text="提交反馈"
    cancel-text="取消"
    @confirm="$emit('confirm')"
    @cancel="$emit('cancel')"
  >
    <template #custom>
      <div class="form-group" style="margin-top: 16px;">
        <label for="feedbackText" style="display: block; margin-bottom: 8px; font-weight: 500; color: var(--text-secondary);">
          {{ feedbackType === 1 ? '请描述您认为回答好的地方：' : '请描述回答存在的问题：' }}
        </label>
        <textarea
          id="feedbackText"
          :value="modelValue"
          @input="$emit('update:modelValue', $event.target.value)"
          :placeholder="feedbackType === 1 ? '例如：回答很清晰、分析有帮助、数据全面等…' : '例如：回答不准确、数据有误、格式问题等...'"
          rows="5"
          style="width: 100%; padding: 12px; border: 2px solid var(--border-default); border-radius: var(--radius-md); font-size: 14px; resize: vertical; font-family: var(--font-sans); color: var(--text-primary); background: var(--bg-surface);"
        ></textarea>
      </div>
    </template>
  </Modal>
</template>

<script setup>
import Modal from './Modal.vue'

defineProps({
  show: { type: Boolean, default: false },
  feedbackType: { type: Number, default: 1 },
  modelValue: { type: String, default: '' }
})

defineEmits(['update:show', 'update:modelValue', 'confirm', 'cancel'])
</script>
