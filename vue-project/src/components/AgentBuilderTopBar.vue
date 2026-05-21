<template>
  <header class="builder-topbar">
    <div class="topbar-left">
      <button class="topbar-back-btn" @click="$emit('back')" title="返回">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M19 12H5"></path>
          <polyline points="12 19 5 12 12 5"></polyline>
        </svg>
      </button>
      <span class="topbar-title">{{ displayName || (editMode ? '编辑智能体' : '创建智能体') }}</span>
      <span v-if="currentStatus" class="topbar-status-badge" :class="currentStatus">
        {{ currentStatus === 'published' ? '已发布' : '草稿' }}
      </span>
    </div>
    <div class="topbar-right">
      <button v-if="currentStatus === 'published'" class="topbar-save-btn outline" @click="$emit('share')">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="18" cy="5" r="3"></circle>
          <circle cx="6" cy="12" r="3"></circle>
          <circle cx="18" cy="19" r="3"></circle>
          <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line>
          <line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line>
        </svg>
        分享
      </button>
      <div class="topbar-save-wrap" :class="{ 'has-tooltip': saveDisabledByPublished }">
        <button
          class="topbar-save-btn outline"
          :disabled="saveDisabledByPublished || saving || publishing"
          @click="$emit('save')"
        >
          <svg v-if="!saving" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path>
            <polyline points="17 21 17 13 7 13 7 21"></polyline>
            <polyline points="7 3 7 8 15 8"></polyline>
          </svg>
          <span v-if="saving" class="btn-spinner"></span>
          {{ saving ? '保存中...' : '保存' }}
        </button>
        <span v-if="saveDisabledByPublished" class="topbar-tooltip">已发布智能体，修改后请点击发布</span>
      </div>
      <button class="topbar-save-btn primary" :disabled="saving || publishing" @click="$emit('publish')">
        <svg v-if="!publishing" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M22 2L11 13"></path>
          <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
        </svg>
        <span v-if="publishing" class="btn-spinner"></span>
        {{ publishing ? '发布中...' : '发布' }}
      </button>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  displayName: { type: String, default: '' },
  editMode: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
  publishing: { type: Boolean, default: false },
  currentStatus: { type: String, default: '' }
})

defineEmits(['back', 'save', 'publish', 'share'])

const saveDisabledByPublished = computed(() => props.currentStatus === 'published')
</script>

<style scoped>
.builder-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  position: sticky;
  top: 0;
  z-index: 20;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.topbar-back-btn {
  width: 36px;
  height: 36px;
  border: 1px solid var(--border-default);
  background: var(--bg-surface);
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  transition: all var(--t-fast);
}

.topbar-back-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-50);
}

.topbar-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.topbar-status-badge {
  padding: 2px 10px;
  border-radius: var(--radius-full);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.topbar-status-badge.draft {
  background: rgba(245, 158, 11, 0.1);
  color: #d97706;
  border: 1px solid rgba(245, 158, 11, 0.2);
}

.topbar-status-badge.published {
  background: rgba(16, 185, 129, 0.1);
  color: var(--success);
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.topbar-save-wrap {
  position: relative;
  display: inline-flex;
}

.topbar-tooltip {
  display: none;
  position: absolute;
  top: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  white-space: nowrap;
  padding: 6px 12px;
  background: var(--bg-muted, #f3f4f6);
  color: var(--text-secondary, #6b7280);
  font-size: 12px;
  border-radius: var(--radius-sm, 6px);
  pointer-events: none;
  z-index: 30;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  border: 1px solid var(--border-light, #e5e7eb);
}

.topbar-tooltip::after {
  content: '';
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  border: 5px solid transparent;
  border-bottom-color: var(--border-light, #e5e7eb);
}

.topbar-save-wrap.has-tooltip:hover .topbar-tooltip {
  display: block;
}

.topbar-save-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 20px;
  border: none;
  border-radius: var(--radius-full);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.topbar-save-btn.outline {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
}

.topbar-save-btn.outline:hover:not(:disabled) {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-50);
}

.topbar-save-btn.primary {
  background: var(--gradient-primary);
  color: white;
  border: none;
}

.topbar-save-btn.primary:hover:not(:disabled) {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
}

.topbar-save-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

.topbar-save-btn.outline .btn-spinner {
  border-color: rgba(0, 0, 0, 0.15);
  border-top-color: var(--primary);
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 767px) {
  .builder-topbar {
    padding: 10px 16px;
  }
  .topbar-title {
    font-size: 14px;
  }
  .topbar-save-btn {
    padding: 6px 14px;
    font-size: 13px;
  }
}
</style>
