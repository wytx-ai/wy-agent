<template>
  <div class="agent-card" @click="handleCardClick">
    <div class="agent-card-top">
      <div class="agent-card-icon-wrap">
        <span class="agent-card-icon">{{ agent.icon || '🤖' }}</span>
      </div>
      <div class="agent-card-badges">
        <span v-if="agent.is_system" class="badge badge-system">系统</span>
        <span v-else-if="isDraft" class="badge badge-draft">草稿</span>
        <span v-else-if="agent.status === 'published' && isOwner" class="badge badge-published">已发布</span>
        <span v-else-if="agent.creator_name" class="badge badge-user">{{ agent.creator_name }}</span>
      </div>
    </div>
    <div class="agent-card-body">
      <h3 class="agent-card-name">{{ agent.name }}</h3>
      <p class="agent-card-desc">{{ agent.description || '智能对话助手' }}</p>
    </div>
    <div class="agent-card-footer">
      <button v-if="isDraft" class="agent-card-start-btn draft-edit-btn" @click.stop="$emit('edit', agent)">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
        </svg>
        继续编辑
      </button>
      <button v-else class="agent-card-start-btn" @click.stop="$emit('start-chat', agent)">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
        </svg>
        开始对话
      </button>
      <div v-if="isOwner" class="agent-card-owner-actions">
        <button v-if="!isDraft" class="agent-card-action-btn" @click.stop="$emit('edit', agent)" title="编辑">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
          </svg>
        </button>
        <button v-if="!isDraft" class="agent-card-action-btn" @click.stop="$emit('share', agent)" title="分享">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="18" cy="5" r="3"></circle>
            <circle cx="6" cy="12" r="3"></circle>
            <circle cx="18" cy="19" r="3"></circle>
            <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line>
            <line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line>
          </svg>
        </button>
        <button class="agent-card-action-btn danger" @click.stop="$emit('delete', agent)" title="删除">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  agent: { type: Object, required: true },
  isOwner: { type: Boolean, default: false }
})

const emit = defineEmits(['start-chat', 'edit', 'delete', 'share'])

const isDraft = computed(() => props.agent.status === 'draft' && props.isOwner)

const handleCardClick = () => {
  if (isDraft.value) {
    emit('edit', props.agent)
  } else {
    emit('start-chat', props.agent)
  }
}
</script>

<style scoped>
.agent-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px;
  cursor: pointer;
  transition: all var(--t-spring, 350ms cubic-bezier(0.34, 1.56, 0.64, 1));
  display: flex;
  flex-direction: column;
  gap: 14px;
  position: relative;
  overflow: hidden;
}

.agent-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--gradient-primary);
  opacity: 0;
  transition: opacity var(--t-fast);
}

.agent-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--primary-100, rgba(124,58,237,0.15));
}

.agent-card:hover::before {
  opacity: 1;
}

.agent-card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.agent-card-icon-wrap {
  width: 52px;
  height: 52px;
  background: var(--bg-muted);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  transition: transform var(--t-fast);
}

.agent-card:hover .agent-card-icon-wrap {
  transform: scale(1.08);
}

.agent-card-badges {
  display: flex;
  gap: 4px;
}

.badge {
  padding: 2px 8px;
  border-radius: var(--radius-full);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.badge-recommend {
  background: var(--gradient-primary);
  color: white;
}

.badge-system {
  background: var(--success-light);
  color: var(--success);
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.badge-draft {
  background: rgba(245, 158, 11, 0.1);
  color: #d97706;
  border: 1px solid rgba(245, 158, 11, 0.2);
}

.badge-published {
  background: rgba(16, 185, 129, 0.1);
  color: var(--success);
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.badge-user {
  background: var(--bg-muted, #f3f4f6);
  color: var(--text-secondary, #6b7280);
  border: 1px solid var(--border-light, #e5e7eb);
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-card-body {
  flex: 1;
}

.agent-card-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.agent-card-desc {
  font-size: 13px;
  color: var(--text-tertiary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.agent-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--border-light);
}

.agent-card-start-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: var(--primary-50, rgba(124,58,237,0.08));
  color: var(--primary);
  border: none;
  border-radius: var(--radius-full);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.agent-card-start-btn:hover {
  background: var(--gradient-primary);
  color: white;
  box-shadow: 0 2px 8px rgba(124, 58, 237, 0.3);
}

.agent-card-start-btn.draft-edit-btn {
  background: rgba(245, 158, 11, 0.08);
  color: #d97706;
  border: 1px solid rgba(245, 158, 11, 0.15);
}

.agent-card-start-btn.draft-edit-btn:hover {
  background: #d97706;
  color: white;
  border-color: transparent;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.agent-card-owner-actions {
  display: flex;
  gap: 4px;
}

.agent-card-action-btn {
  width: 30px;
  height: 30px;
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

.agent-card-action-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-50);
}

.agent-card-action-btn.danger:hover {
  border-color: var(--danger);
  color: var(--danger);
  background: var(--danger-light);
}
</style>
