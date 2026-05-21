<template>
  <div class="admin-settings-overlay">
    <div class="admin-settings-container" @click.stop>
      <div class="admin-settings-header">
        <h2 class="admin-settings-title">
          <svg v-if="currentTab === 'users'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
          <svg v-else-if="currentTab === 'mcp'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>
          <svg v-else-if="currentTab === 'agents'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"></path><path d="M6 21v-2a6 6 0 0 1 12 0v2"></path><circle cx="12" cy="6" r="1"></circle></svg>
          <svg v-else-if="currentTab === 'skills'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
          <svg v-else-if="currentTab === 'config'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
          {{ tabTitle }}
        </h2>
        <button class="admin-settings-close" @click="$emit('close')">&times;</button>
      </div>

      <div class="admin-settings-body">
        <UserManagementTab
          v-if="currentTab === 'users'"
          :user-modal-mode="userModalMode"
          :users="users"
          :current-user="currentUser"
          :current-user-id="currentUserId"
          :current-group="currentGroup"
          :user-form="userForm"
          :user-groups="userGroups"
          :group-form="groupForm"
          :password-form="passwordForm"
          @open-user-create="$emit('user-open-create')"
          @open-user-edit="$emit('user-open-edit', $event)"
          @save-user="$emit('user-save')"
          @delete-user="$emit('user-delete', $event)"
          @toggle-active="$emit('user-toggle-active', $event)"
          @reset-password="$emit('user-reset-password', $event)"
          @confirm-reset-password="$emit('user-confirm-reset-password')"
          @back-to-user-list="$emit('user-back-to-list')"
          @show-groups="$emit('user-show-groups')"
          @open-group-create="$emit('group-open-create')"
          @open-group-edit="$emit('group-open-edit', $event)"
          @save-group="$emit('group-save')"
          @delete-group="$emit('group-delete', $event)"
          @back-to-group-list="$emit('group-back-to-list')"
          @update:user-form="$emit('update:user-form', $event)"
          @update:group-form="$emit('update:group-form', $event)"
          @update:password-form="$emit('update:password-form', $event)"
        />

        <McpManagementTab
          v-if="currentTab === 'mcp'"
          :mcp-modal-mode="mcpModalMode"
          :mcp-servers="mcpServers"
          :current-mcp-server="currentMcpServer"
          :mcp-form="mcpForm"
          :test-status="testStatus"
          :test-message="testMessage"
          :mcp-tools="mcpTools"
          :selected-tool="selectedTool"
          :tool-params="toolParams"
          :tool-result="toolResult"
          :tool-loading="toolLoading"
          :all-users="allUsers"
          :all-user-groups="allUserGroups"
          :mcp-perm-user-ids="mcpPermUserIds"
          :mcp-perm-group-ids="mcpPermGroupIds"
          :tool-descriptions="toolDescriptions"
          :tool-desc-loading="toolDescLoading"
          :tool-desc-server-tools="toolDescServerTools"
          :tool-desc-tools-loading="toolDescToolsLoading"
          @open-create="$emit('mcp-open-create')"
          @open-edit="$emit('mcp-open-edit', $event)"
          @open-test="$emit('mcp-open-test', $event)"
          @open-permissions="$emit('mcp-open-permissions', $event)"
          @open-tool-descriptions="$emit('mcp-open-tool-descriptions', $event)"
          @delete="$emit('mcp-delete', $event)"
          @toggle-active="$emit('mcp-toggle-active', $event)"
          @save="$emit('mcp-save')"
          @back-to-list="$emit('mcp-back-to-list')"
          @test-connection="$emit('mcp-test-connection')"
          @load-tools="$emit('mcp-load-tools')"
          @select-tool="$emit('mcp-select-tool', $event)"
          @call-tool="$emit('mcp-call-tool')"
          @update:mcp-form="$emit('update:mcp-form', $event)"
          @toggle-perm-user="$emit('mcp-toggle-perm-user', $event)"
          @toggle-perm-group="$emit('mcp-toggle-perm-group', $event)"
          @save-permissions="$emit('mcp-save-permissions')"
          @save-tool-descriptions="$emit('mcp-save-tool-descriptions')"
          @skip-tool-descriptions="$emit('mcp-skip-tool-descriptions')"
          @update:tool-descriptions="$emit('update:tool-descriptions', $event)"
          @load-tool-descriptions="$emit('mcp-load-tool-descriptions')"
        />

        <AgentManagementTab
          v-if="currentTab === 'agents'"
          :agent-profile-modal-mode="agentProfileModalMode"
          :agent-profiles="agentProfiles"
          :current-agent-profile="currentAgentProfile"
          :all-users="agentPermAllUsers"
          :all-user-groups="agentPermAllUserGroups"
          :agent-perm-user-ids="agentPermUserIds"
          :agent-perm-group-ids="agentPermGroupIds"
          @open-permissions="$emit('agent-open-permissions', $event)"
          @delete="$emit('agent-delete', $event)"
          @toggle-active="$emit('agent-toggle-active', $event)"
          @back-to-list="$emit('agent-back-to-list')"
          @toggle-perm-user="$emit('agent-toggle-perm-user', $event)"
          @toggle-perm-group="$emit('agent-toggle-perm-group', $event)"
          @save-permissions="$emit('agent-save-permissions')"
        />

        <SkillManagementTab
          v-if="currentTab === 'skills'"
          :skill-modal-mode="skillModalMode"
          :skills="skillList"
          :skill-form="skillForm"
          @open-create="$emit('skill-open-create')"
          @open-edit="$emit('skill-open-edit', $event)"
          @delete="$emit('skill-delete', $event)"
          @toggle-active="$emit('skill-toggle-active', $event)"
          @save="$emit('skill-save')"
          @back-to-list="$emit('skill-back-to-list')"
          @update:skill-form="$emit('update:skill-form', $event)"
        />

        <AgentConfigTab
          v-if="currentTab === 'config'"
          :config-modal-mode="configModalMode"
          :configs="agentConfigs"
          :edit-values="configEditValues"
          :loading="configLoading"
          :test-llm-status="testLlmStatus"
          :test-llm-message="testLlmMessage"
          @enter-edit="$emit('config-enter-edit')"
          @cancel-edit="$emit('config-cancel-edit')"
          @save="$emit('config-save')"
          @update:edit-values="$emit('update:config-edit-values', $event)"
          @test-llm="$emit('config-test-llm')"
        />

      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import UserManagementTab from './UserManagementTab.vue'
import McpManagementTab from './McpManagementTab.vue'
import AgentManagementTab from './AgentManagementTab.vue'
import SkillManagementTab from './SkillManagementTab.vue'
import AgentConfigTab from './AgentConfigTab.vue'

const props = defineProps({
  currentTab: { type: String, default: 'users' },
  // User management
  userModalMode: { type: String, default: 'user-list' },
  users: { type: Array, default: () => [] },
  currentUser: { type: Object, default: null },
  currentUserId: { type: [Number, String, null], default: null },
  currentGroup: { type: Object, default: null },
  userForm: { type: Object, default: () => ({}) },
  userGroups: { type: Array, default: () => [] },
  groupForm: { type: Object, default: () => ({}) },
  passwordForm: { type: Object, default: () => ({}) },
  // MCP management
  mcpModalMode: { type: String, default: 'list' },
  mcpServers: { type: Array, default: () => [] },
  currentMcpServer: { type: Object, default: null },
  mcpForm: { type: Object, default: () => ({}) },
  testStatus: { type: String, default: null },
  testMessage: { type: String, default: '' },
  mcpTools: { type: Array, default: () => [] },
  selectedTool: { type: Object, default: null },
  toolParams: { type: Object, default: () => ({}) },
  toolResult: { type: [Object, String, null], default: null },
  toolLoading: { type: Boolean, default: false },
  allUsers: { type: Array, default: () => [] },
  allUserGroups: { type: Array, default: () => [] },
  mcpPermUserIds: { type: Array, default: () => [] },
  mcpPermGroupIds: { type: Array, default: () => [] },
  toolDescriptions: { type: Object, default: () => ({}) },
  toolDescLoading: { type: Boolean, default: false },
  toolDescServerTools: { type: Array, default: () => [] },
  toolDescToolsLoading: { type: Boolean, default: false },
  // Agent management
  agentProfileModalMode: { type: String, default: 'list' },
  agentProfiles: { type: Array, default: () => [] },
  currentAgentProfile: { type: Object, default: null },
  agentPermAllUsers: { type: Array, default: () => [] },
  agentPermAllUserGroups: { type: Array, default: () => [] },
  agentPermUserIds: { type: Array, default: () => [] },
  agentPermGroupIds: { type: Array, default: () => [] },
  // Skill management
  skillModalMode: { type: String, default: 'list' },
  skillList: { type: Array, default: () => [] },
  skillForm: { type: Object, default: () => ({}) },
  // Agent config management
  configModalMode: { type: String, default: 'view' },
  agentConfigs: { type: Array, default: () => [] },
  configEditValues: { type: Object, default: () => ({}) },
  configLoading: { type: Boolean, default: false },
  testLlmStatus: { type: String, default: 'idle' },
  testLlmMessage: { type: String, default: '' }
})

const tabTitle = computed(() => {
  const map = { users: '用户管理', mcp: 'MCP 管理', agents: '智能体管理', skills: '技能管理', config: 'Agent 配置' }
  return map[props.currentTab] || '管理'
})

defineEmits([
  'close',
  // User management
  'user-open-create', 'user-open-edit', 'user-save', 'user-delete',
  'user-toggle-active',
  'user-reset-password', 'user-confirm-reset-password', 'user-back-to-list',
  'user-show-groups',
  'group-open-create', 'group-open-edit', 'group-save', 'group-delete', 'group-back-to-list',
  'update:user-form', 'update:group-form', 'update:password-form',
  // MCP management
  'mcp-open-create', 'mcp-open-edit', 'mcp-open-test', 'mcp-open-permissions',
  'mcp-open-tool-descriptions', 'mcp-delete',
  'mcp-toggle-active', 'mcp-save', 'mcp-back-to-list',
  'mcp-test-connection', 'mcp-load-tools', 'mcp-select-tool', 'mcp-call-tool',
  'update:mcp-form',
  'mcp-toggle-perm-user', 'mcp-toggle-perm-group', 'mcp-save-permissions',
  'mcp-save-tool-descriptions', 'mcp-skip-tool-descriptions', 'update:tool-descriptions',
  'mcp-load-tool-descriptions',
  // Agent management
  'agent-open-permissions', 'agent-delete',
  'agent-toggle-active', 'agent-back-to-list',
  'agent-toggle-perm-user', 'agent-toggle-perm-group', 'agent-save-permissions',
  // Skill management
  'skill-open-create', 'skill-open-edit', 'skill-delete',
  'skill-toggle-active', 'skill-save', 'skill-back-to-list',
  'update:skill-form',
  // Agent config management
  'config-enter-edit', 'config-cancel-edit', 'config-save',
  'update:config-edit-values', 'config-test-llm'
])
</script>
