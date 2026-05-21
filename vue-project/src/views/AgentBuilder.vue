<template>
  <div class="agent-builder-page">
    <AgentBuilderTopBar
      :display-name="form.name"
      :edit-mode="isEditMode"
      :saving="saving"
      :publishing="publishing"
      :current-status="form.status"
      @back="goBack"
      @save="handleSave"
      @publish="handlePublish"
      @share="showShareModal = true"
    />

    <div class="builder-body">
      <!-- Left: config panel -->
      <div class="builder-config">
        <AgentBuilderBasicInfo v-model="basicInfo" />

        <AgentBuilderPrompt
          v-model="form.systemPrompt"
        />

        <AgentBuilderTools
          v-model="form.mcp_servers"
          :servers="availableMcpServers"
        />

        <AgentBuilderSkills
          v-model="form.skill_ids"
          :skills="availableSkills"
        />
      </div>

      <!-- Right: preview panel -->
      <div class="builder-preview">
        <AgentBuilderPreview
          :form="form"
          :custom-content="form.systemPrompt"
          :available-mcp-servers="availableMcpServers"
          :available-skills="availableSkills"
          :agent-id="agentId"
        />
      </div>
    </div>

    <!-- Toast -->
    <ToastNotification ref="toastRef" />

    <!-- Unsaved changes confirm modal -->
    <Modal
      v-model:show="showLeaveModal"
      title="未保存的更改"
      message="当前页面有未保存的修改，确定要离开吗？"
      icon="⚠️"
      :show-cancel="true"
      confirm-text="离开"
      cancel-text="留在此页"
      @confirm="confirmLeave"
      @cancel="cancelLeave"
    />

    <!-- Share modal -->
    <AgentShareModal
      v-if="showShareModal && agentId"
      :profile-id="agentId"
      @close="showShareModal = false"
      @error="toastRef?.error($event)"
      @saved="toastRef?.success('分享设置已保存')"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute, onBeforeRouteLeave } from 'vue-router'
import api from '../api/index.js'
import AgentBuilderTopBar from '../components/AgentBuilderTopBar.vue'
import AgentBuilderBasicInfo from '../components/AgentBuilderBasicInfo.vue'
import AgentBuilderPrompt from '../components/AgentBuilderPrompt.vue'
import AgentBuilderTools from '../components/AgentBuilderTools.vue'
import AgentBuilderSkills from '../components/AgentBuilderSkills.vue'
import AgentBuilderPreview from '../components/AgentBuilderPreview.vue'
import AgentShareModal from '../components/AgentShareModal.vue'
import ToastNotification from '../components/ToastNotification.vue'
import Modal from '../components/Modal.vue'

const router = useRouter()
const route = useRoute()
const toastRef = ref(null)

const agentId = computed(() => route.params.agentId || null)
const isEditMode = computed(() => !!agentId.value)

const saving = ref(false)
const publishing = ref(false)
const showShareModal = ref(false)
const availableMcpServers = ref([])
const availableSkills = ref([])

const form = reactive({
  name: '',
  icon: '🤖',
  description: '',
  systemPrompt: '',
  mcp_servers: [],             // [{id, enabled_tools}]
  skill_ids: [],
  status: ''                   // 'draft' | 'published' | '' (unsaved)
})

// ── Dirty check: detect unsaved changes ──
const savedSnapshot = ref('')

const takeSnapshot = () => {
  savedSnapshot.value = JSON.stringify({
    name: form.name,
    icon: form.icon,
    description: form.description,
    systemPrompt: form.systemPrompt,
    mcp_servers: form.mcp_servers.map(s => ({ id: s.id, enabled_tools: s.enabled_tools })),
    skill_ids: [...form.skill_ids]
  })
}

const isDirty = computed(() => {
  const current = JSON.stringify({
    name: form.name,
    icon: form.icon,
    description: form.description,
    systemPrompt: form.systemPrompt,
    mcp_servers: form.mcp_servers.map(s => ({ id: s.id, enabled_tools: s.enabled_tools })),
    skill_ids: [...form.skill_ids]
  })
  return current !== savedSnapshot.value
})

// Confirm modal for unsaved changes
const showLeaveModal = ref(false)
let pendingLeave = null

const confirmLeave = () => {
  showLeaveModal.value = false
  if (pendingLeave) {
    const next = pendingLeave
    pendingLeave = null
    next()
  }
}

const cancelLeave = () => {
  showLeaveModal.value = false
  pendingLeave = null
}

// Guard: Vue Router navigation
onBeforeRouteLeave((to, from, next) => {
  if (isDirty.value) {
    pendingLeave = next
    showLeaveModal.value = true
  } else {
    next()
  }
})

// Guard: browser tab close / refresh
const beforeUnloadHandler = (e) => {
  if (isDirty.value) {
    e.preventDefault()
    e.returnValue = ''
  }
}

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', beforeUnloadHandler)
})

// Computed two-way binding for BasicInfo sub-component
const basicInfo = computed({
  get: () => ({ name: form.name, icon: form.icon, description: form.description }),
  set: (val) => {
    form.name = val.name
    form.icon = val.icon
    form.description = val.description
  }
})

// Load available options (MCP servers, skills, prompts)
const loadOptions = async () => {
  try {
    const [mcpRes, skillsRes] = await Promise.all([
      api.get('/agent-profiles/options/mcp'),
      api.get('/agent-profiles/options/skills')
    ])
    availableMcpServers.value = mcpRes.data.servers || []
    availableSkills.value = skillsRes.data.skills || []
  } catch (e) {
    console.error('加载选项失败:', e)
    toastRef.value?.error(e.response?.data?.detail || e.message || '加载选项失败')
  }
}

// Load existing agent data for edit mode
const loadAgent = async (id) => {
  try {
    const res = await api.get(`/agent-profiles/${id}`)
    const agent = res.data.profile || res.data
    form.name = agent.name || ''
    form.icon = agent.icon || '🤖'
    form.description = agent.description || ''
    form.status = agent.status || 'draft'
    form.systemPrompt = agent.system_prompt || ''
    form.mcp_servers = (agent.mcp_servers || []).map(s => ({
      id: s.id,
      enabled_tools: s.enabled_tools !== undefined ? s.enabled_tools : null
    }))
    form.skill_ids = (agent.skills || []).map(s => s.id)
  } catch (e) {
    console.error('加载智能体数据失败:', e)
    toastRef.value?.error(e.response?.data?.detail || e.message || '加载智能体数据失败')
    router.push('/marketplace')
  }
  takeSnapshot() // Record clean state after load
}

// Unified save logic
const saveAgent = async (targetStatus) => {
  if (!form.name.trim()) {
    toastRef.value?.error('请输入智能体名称')
    return
  }

  const isPublish = targetStatus === 'published'
  if (isPublish) {
    publishing.value = true
  } else {
    saving.value = true
  }

  try {
    // Determine actual status to save:
    // - If publishing → always 'published'
    // - If saving a published agent → keep 'published'
    // - If saving draft / new → 'draft'
    let statusToSave = targetStatus
    if (targetStatus === 'draft' && form.status === 'published') {
      statusToSave = 'published' // Don't downgrade published to draft on save
    }

    const payload = {
      name: form.name,
      description: form.description,
      icon: form.icon || '🤖',
      mcp_servers: form.mcp_servers,
      skill_ids: form.skill_ids,
      system_prompt: form.systemPrompt,
      status: statusToSave
    }

    if (isEditMode.value) {
      await api.put(`/agent-profiles/my/${agentId.value}`, payload)
      form.status = statusToSave
      takeSnapshot()
      toastRef.value?.success(isPublish ? '智能体已发布' : '智能体已保存')
    } else {
      const res = await api.post('/agent-profiles', payload)
      const newProfile = res.data.profile
      form.status = statusToSave
      takeSnapshot()
      toastRef.value?.success(isPublish ? '智能体已创建并发布' : '智能体已保存为草稿')
      // Switch to edit mode after first save
      if (newProfile && newProfile.id) {
        router.replace(`/agent/${newProfile.id}/edit`)
      }
    }
  } catch (e) {
    const msg = e.response?.data?.detail || '保存失败'
    toastRef.value?.error(msg)
  } finally {
    saving.value = false
    publishing.value = false
  }
}

const handleSave = () => saveAgent('draft')
const handlePublish = () => saveAgent('published')

const goBack = () => {
  router.push('/marketplace')
}

onMounted(async () => {
  window.addEventListener('beforeunload', beforeUnloadHandler)
  await loadOptions()
  if (agentId.value) {
    await loadAgent(agentId.value)
  } else {
    takeSnapshot() // Record clean state for new agent
  }
})
</script>

<style scoped>
.agent-builder-page {
  min-height: 100vh;
  background: var(--bg-base);
  display: flex;
  flex-direction: column;
}

.builder-body {
  flex: 1;
  display: flex;
  max-width: 1400px;
  width: 100%;
  margin: 0 auto;
  padding: 24px;
  gap: 24px;
}

.builder-config {
  flex: 6;
  display: flex;
  flex-direction: column;
  gap: 28px;
  min-width: 0;
}

.builder-preview {
  flex: 4;
  position: sticky;
  top: 80px;
  align-self: flex-start;
  min-width: 0;
}

/* Mobile: stack vertically */
@media (max-width: 900px) {
  .builder-body {
    flex-direction: column;
    padding: 16px;
  }
  .builder-preview {
    position: static;
  }
}
</style>
