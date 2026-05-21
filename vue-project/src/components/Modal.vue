<template>
  <div v-if="show" class="modal" @click="handleBackdropClick">
    <div class="modal-content" @click.stop>
      <div class="modal-header">
        <div v-if="icon" class="modal-icon">{{ icon }}</div>
        <h2 class="modal-title">{{ title }}</h2>
        <span v-if="showClose" class="close" @click="close">&times;</span>
      </div>
      <div class="modal-body">
        <p v-if="message">{{ message }}</p>
        <div v-if="details" class="modal-details">
          <div v-for="(detail, key) in details" :key="key" class="detail-item">
            <span class="detail-label">{{ key }}：</span>
            <span class="detail-value">{{ detail }}</span>
          </div>
        </div>
        <div v-if="htmlContent" v-html="htmlContent"></div>
        <slot name="custom"></slot>
      </div>
      <div v-if="showFooter" class="modal-footer">
        <button 
          v-if="showCancel" 
          @click="handleCancel" 
          class="btn btn-secondary"
        >
          {{ cancelText }}
        </button>
        <button 
          @click="handleConfirm" 
          class="btn btn-primary"
        >
          {{ confirmText }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'

const props = defineProps({
  show: {
    type: Boolean,
    default: false
  },
  title: {
    type: String,
    default: '提示'
  },
  message: {
    type: String,
    default: ''
  },
  details: {
    type: Object,
    default: null
  },
  htmlContent: {
    type: String,
    default: ''
  },
  icon: {
    type: String,
    default: ''
  },
  showClose: {
    type: Boolean,
    default: true
  },
  showFooter: {
    type: Boolean,
    default: true
  },
  showCancel: {
    type: Boolean,
    default: false
  },
  confirmText: {
    type: String,
    default: '确定'
  },
  cancelText: {
    type: String,
    default: '取消'
  },
  closeOnBackdrop: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:show', 'confirm', 'cancel'])

const close = () => {
  emit('update:show', false)
}

const handleBackdropClick = () => {
  if (props.closeOnBackdrop) {
    close()
  }
}

const handleConfirm = () => {
  emit('confirm')
  close()
}

const handleCancel = () => {
  emit('cancel')
  close()
}

// 监听show变化，处理ESC键和body overflow
// 保存原始body overflow设置
let originalOverflow = ''
let didSetOverflow = false

watch(() => props.show, (newVal) => {
  if (newVal) {
    document.addEventListener('keydown', handleKeydown)
    // 保存当前body的overflow设置
    originalOverflow = document.body.style.overflow
    didSetOverflow = true
    document.body.style.overflow = 'hidden'
  } else {
    document.removeEventListener('keydown', handleKeydown)
    // 恢复body的overflow设置
    if (didSetOverflow) {
      document.body.style.overflow = originalOverflow
      didSetOverflow = false
    }
  }
})

// 在组件销毁时恢复body overflow
onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown)
  if (didSetOverflow) {
    document.body.style.overflow = originalOverflow
  }
})

const handleKeydown = (e) => {
  // ESC键不再关闭弹窗
}
</script>

<style scoped>
/* Modal.vue 作为通用小弹窗，宽度比全局默认的 900px 小 */
.modal-content {
  max-width: 500px;
}

/* 以下类只在 Modal.vue 的 template 中使用 */
.modal-icon {
  font-size: 24px;
  margin-right: 12px;
}
.modal-details {
  background: #f9fafb;
  border-radius: 6px;
  padding: 16px;
  margin-top: 16px;
}
.detail-item {
  display: flex;
  margin-bottom: 8px;
}
.detail-item:last-child {
  margin-bottom: 0;
}
.detail-label {
  font-weight: 500;
  color: #6b7280;
  min-width: 80px;
}
.detail-value {
  color: #374151;
  flex: 1;
}

/* 小屏幕下 footer 改为纵向排列 */
@media (max-width: 767px) {
  .modal-content {
    width: 95%;
  }
  .modal-footer {
    flex-direction: column;
  }
  .modal-footer .btn {
    width: 100%;
  }
}
</style>
