<template>
  <div v-if="show" class="limit-modal-overlay">
    <div class="limit-modal-container" @click.stop>
      <div class="limit-modal-header">
        <div class="limit-icon">⚠️</div>
        <h2 class="limit-title">今日对话次数已达上限</h2>
      </div>
      <div class="limit-modal-body">
        <div class="limit-stats">
          <div class="stat-item">
            <div class="stat-label">今日已用</div>
            <div class="stat-value">{{ currentUsage || '--' }}</div>
          </div>
          <div class="stat-divider">/</div>
          <div class="stat-item">
            <div class="stat-label">每日限制</div>
            <div class="stat-value">{{ dailyLimit || '--' }}</div>
          </div>
        </div>
        <div class="limit-tip">
          <div class="tip-icon">💡</div>
          <div class="tip-text">请明天再试，或联系管理员增加限制</div>
        </div>
      </div>
      <div class="limit-modal-footer">
        <button class="limit-btn" @click="$emit('close')">知道了</button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  show: { type: Boolean, default: false },
  currentUsage: { type: String, default: '' },
  dailyLimit: { type: String, default: '' }
})

defineEmits(['close'])
</script>
