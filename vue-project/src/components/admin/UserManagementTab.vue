<template>
  <div>
    <!-- ========== 用户列表视图 ========== -->
    <div v-if="userModalMode === 'user-list'">
      <div style="margin-bottom:12px;display:flex;justify-content:space-between;align-items:center;">
        <div style="display:flex;gap:8px;">
          <button class="mcp-action-btn mcp-btn-primary" @click="$emit('open-user-create')">+ 添加用户</button>
          <button class="mcp-action-btn" @click="$emit('show-groups')">用户组管理</button>
        </div>
      </div>
      <div v-if="users.length === 0" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">暂无用户</div>
      <table v-else class="mcp-table">
        <thead>
          <tr><th>用户名</th><th>姓名</th><th>角色</th><th>用户组</th><th>状态</th><th>日限制</th><th>操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>{{ user.username }}</td>
            <td>{{ user.full_name || '-' }}</td>
            <td>
              <span class="mcp-status-badge" :class="user.role === 'admin' ? 'mcp-status-active' : 'mcp-status-inactive'">
                {{ user.role === 'admin' ? '管理员' : '用户' }}
              </span>
            </td>
            <td>{{ user.group_name || '-' }}</td>
            <td>
              <span
                class="mcp-status-badge"
                :class="user.is_active ? 'mcp-status-active' : 'mcp-status-inactive'"
                style="cursor:pointer;"
                @click="$emit('toggle-active', user)"
              >
                {{ user.is_active ? '启用' : '禁用' }}
              </span>
            </td>
            <td>{{ user.daily_chat_limit }}</td>
            <td>
              <div class="mcp-action-group">
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-user-edit', user)">编辑</button>
                <button class="mcp-action-btn mcp-btn-test" @click="$emit('reset-password', user)">重置密码</button>
                <button class="mcp-action-btn mcp-btn-delete" @click="$emit('delete-user', user)" :disabled="user.id === currentUserId">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ========== 用户创建/编辑表单 ========== -->
    <div v-if="userModalMode === 'user-create' || userModalMode === 'user-edit'">
      <div style="margin-bottom:12px;">
        <button class="admin-back-btn" @click="$emit('back-to-user-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回用户列表</button>
      </div>
      <h3 style="margin:0 0 16px;font-size:16px;">{{ userModalMode === 'user-create' ? '添加新用户' : '编辑用户' }}</h3>
      <div class="admin-form-card">
      <div class="mcp-form-group">
        <label>用户名 *</label>
        <input :value="userForm.username" @input="updateUserForm('username', $event.target.value)" type="text" placeholder="请输入用户名" :disabled="userModalMode === 'user-edit'" />
      </div>
      <div v-if="userModalMode === 'user-create'" class="mcp-form-group">
        <label>密码 *</label>
        <input :value="userForm.password" @input="updateUserForm('password', $event.target.value)" type="password" placeholder="请输入密码" />
      </div>
      <div class="mcp-form-group">
        <label>姓名</label>
        <input :value="userForm.full_name" @input="updateUserForm('full_name', $event.target.value)" type="text" placeholder="请输入姓名" />
      </div>
      <div class="user-form-row">
        <div class="mcp-form-group" style="flex:1;">
          <label>角色</label>
          <select :value="userForm.role" @change="updateUserForm('role', $event.target.value)">
            <option value="user">普通用户</option>
            <option value="admin">管理员</option>
          </select>
        </div>
        <div class="mcp-form-group" style="flex:1;">
          <label>用户组</label>
          <select :value="userForm.group_id" @change="updateUserForm('group_id', $event.target.value ? Number($event.target.value) : null)">
            <option :value="null">无</option>
            <option v-for="g in userGroups" :key="g.id" :value="g.id">{{ g.name }}</option>
          </select>
        </div>
      </div>
      <div class="user-form-row">
        <div class="mcp-form-group" style="flex:1;">
          <label>日限制</label>
          <input :value="userForm.daily_chat_limit" @input="updateUserForm('daily_chat_limit', Number($event.target.value))" type="number" min="0" />
        </div>
        <div class="mcp-form-group" style="flex:1;">
          <label>状态</label>
          <select :value="userForm.is_active" @change="updateUserForm('is_active', $event.target.value === 'true')">
            <option :value="true">启用</option>
            <option :value="false">禁用</option>
          </select>
        </div>
      </div>
      </div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-user-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save-user')">保存</button>
      </div>
    </div>

    <!-- ========== 重置密码视图 ========== -->
    <div v-if="userModalMode === 'reset-password' && currentUser">
      <div style="margin-bottom:12px;">
        <button class="admin-back-btn" @click="$emit('back-to-user-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回用户列表</button>
      </div>
      <h3 style="margin:0 0 16px;font-size:16px;">重置密码</h3>
      <div class="admin-info-card">
        <p><strong>用户名：</strong>{{ currentUser.username }}</p>
        <p><strong>姓名：</strong>{{ currentUser.full_name || '-' }}</p>
        <p><strong>角色：</strong>{{ currentUser.role === 'admin' ? '管理员' : '用户' }}</p>
      </div>
      <div class="mcp-form-group">
        <label>新密码 *</label>
        <input :value="passwordForm.new_password" @input="updatePasswordForm($event.target.value)" type="password" placeholder="请输入新密码" />
      </div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-user-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('confirm-reset-password')">确认重置</button>
      </div>
    </div>

    <!-- ========== 用户组列表视图 ========== -->
    <div v-if="userModalMode === 'group-list'">
      <div style="margin-bottom:12px;display:flex;justify-content:space-between;align-items:center;">
        <button class="admin-back-btn" @click="$emit('back-to-user-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回用户列表</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('open-group-create')">+ 创建用户组</button>
      </div>
      <div v-if="userGroups.length === 0" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">暂无用户组</div>
      <table v-else class="mcp-table">
        <thead>
          <tr><th>名称</th><th>描述</th><th>日限额</th><th>成员数</th><th>操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="group in userGroups" :key="group.id">
            <td>{{ group.name }}</td>
            <td>{{ group.description || '-' }}</td>
            <td>{{ group.daily_chat_limit }}</td>
            <td>{{ group.member_count }}</td>
            <td>
              <div class="mcp-action-group">
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-group-edit', group)">编辑</button>
                <button class="mcp-action-btn mcp-btn-delete" @click="$emit('delete-group', group.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ========== 用户组创建/编辑表单 ========== -->
    <div v-if="userModalMode === 'group-create' || userModalMode === 'group-edit'">
      <div style="margin-bottom:12px;">
        <button class="admin-back-btn" @click="$emit('back-to-group-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回用户组列表</button>
      </div>
      <h3 style="margin:0 0 16px;font-size:16px;">{{ userModalMode === 'group-create' ? '创建用户组' : '编辑用户组' }}</h3>
      <div class="mcp-form-group">
        <label>名称 *</label>
        <input :value="groupForm.name" @input="updateGroupForm('name', $event.target.value)" type="text" placeholder="请输入用户组名称" />
      </div>
      <div class="mcp-form-group">
        <label>描述</label>
        <textarea :value="groupForm.description" @input="updateGroupForm('description', $event.target.value)" rows="3" placeholder="可选的描述信息"></textarea>
      </div>
      <div class="mcp-form-group">
        <label>日限额</label>
        <input :value="groupForm.daily_chat_limit" @input="updateGroupForm('daily_chat_limit', Number($event.target.value))" type="number" min="0" />
      </div>
      <div class="mcp-form-group">
        <label>选择成员</label>
        <div class="user-checkbox-list" v-if="users.length > 0">
          <label v-for="user in users" :key="user.id" class="user-checkbox-item">
            <input
              type="checkbox"
              :checked="(groupForm.user_ids || []).includes(user.id)"
              @change="toggleGroupUser(user.id, $event.target.checked)"
            />
            <span class="user-checkbox-name">{{ user.username }}</span>
            <span class="user-checkbox-detail">{{ user.full_name || '' }}</span>
            <span v-if="user.group_name && user.group_id !== (currentGroup && currentGroup.id)" class="user-checkbox-group">{{ user.group_name }}</span>
          </label>
        </div>
        <div v-else style="color:var(--text-tertiary);font-size:13px;">暂无用户</div>
      </div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-group-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save-group')">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  userModalMode: { type: String, default: 'user-list' },
  users: { type: Array, default: () => [] },
  currentUser: { type: Object, default: null },
  currentUserId: { type: [Number, String, null], default: null },
  currentGroup: { type: Object, default: null },
  userForm: { type: Object, default: () => ({}) },
  userGroups: { type: Array, default: () => [] },
  groupForm: { type: Object, default: () => ({}) },
  passwordForm: { type: Object, default: () => ({}) }
})

const emit = defineEmits([
  'open-user-create', 'open-user-edit', 'save-user', 'delete-user', 'toggle-active',
  'reset-password', 'confirm-reset-password', 'back-to-user-list',
  'show-groups', 'open-group-create', 'open-group-edit', 'save-group', 'delete-group', 'back-to-group-list',
  'update:user-form', 'update:group-form', 'update:password-form'
])

const updateUserForm = (field, value) => {
  emit('update:user-form', { ...props.userForm, [field]: value })
}

const updateGroupForm = (field, value) => {
  emit('update:group-form', { ...props.groupForm, [field]: value })
}

const updatePasswordForm = (value) => {
  emit('update:password-form', { new_password: value })
}

const toggleGroupUser = (userId, checked) => {
  const current = props.groupForm.user_ids || []
  const updated = checked
    ? [...current, userId]
    : current.filter(id => id !== userId)
  emit('update:group-form', { ...props.groupForm, user_ids: updated })
}
</script>

<style scoped>
.user-form-row {
  display: flex;
  gap: 12px;
}

.user-checkbox-list {
  max-height: 240px;
  overflow-y: auto;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  padding: 4px 0;
}

.user-checkbox-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  cursor: pointer;
  font-size: 13px;
  transition: background var(--t-fast);
}

.user-checkbox-item:hover {
  background: var(--bg-muted);
}

.user-checkbox-item input[type="checkbox"] {
  flex-shrink: 0;
  width: 15px;
  height: 15px;
  cursor: pointer;
}

.user-checkbox-name {
  font-weight: 500;
  color: var(--text-primary);
}

.user-checkbox-detail {
  color: var(--text-tertiary);
  font-size: 12px;
}

.user-checkbox-group {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
}

</style>
