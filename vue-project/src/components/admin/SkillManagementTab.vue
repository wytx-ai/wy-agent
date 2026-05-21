<template>
  <div>
    <div v-if="skillModalMode === 'list'">
      <div style="margin-bottom:12px;text-align:right;">
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('open-create')">+ 创建技能</button>
      </div>
      <div v-if="skills.length === 0" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">暂无技能配置</div>
      <table v-else class="mcp-table">
        <thead><tr><th>名称</th><th>描述</th><th>状态</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="skill in skills" :key="skill.id">
            <td>{{ skill.name }}</td>
            <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{{ skill.description || '-' }}</td>
            <td>
              <span class="mcp-status-badge" :class="skill.is_active ? 'mcp-status-active' : 'mcp-status-inactive'" @click="$emit('toggle-active', skill)" style="cursor:pointer;">
                {{ skill.is_active ? '启用' : '停用' }}
              </span>
            </td>
            <td>
              <div class="mcp-action-group">
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-edit', skill)">编辑</button>
                <button class="mcp-action-btn mcp-btn-delete" @click="$emit('delete', skill.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="skillModalMode === 'create' || skillModalMode === 'edit'">
      <div style="margin-bottom:12px;"><button class="mcp-action-btn" @click="$emit('back-to-list')">← 返回列表</button></div>
      <div class="mcp-form-group">
        <label>名称 *</label>
        <input :value="skillForm.name" @input="updateForm('name', $event.target.value)" type="text" placeholder="技能名称（英文，作为目录名）" />
      </div>
      <div class="mcp-form-group">
        <label>描述</label>
        <input :value="skillForm.description" @input="updateForm('description', $event.target.value)" type="text" placeholder="简要描述该技能的用途" />
      </div>
      <div class="mcp-form-group">
        <label>技能内容（Markdown）</label>
        <textarea
          :value="skillForm.content"
          @input="updateForm('content', $event.target.value)"
          rows="16"
          placeholder="编写技能的 Markdown 内容，将自动保存为 SKILL.md 文件"
          style="font-family: monospace; font-size: 13px; line-height: 1.5;"
        ></textarea>
      </div>
      <div style="text-align:right;margin-top:16px;">
        <button class="mcp-action-btn" @click="$emit('back-to-list')" style="margin-right:8px;">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save')">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  skillModalMode: { type: String, default: 'list' },
  skills: { type: Array, default: () => [] },
  skillForm: { type: Object, default: () => ({}) }
})

const emit = defineEmits([
  'open-create', 'open-edit', 'delete', 'toggle-active',
  'save', 'back-to-list', 'update:skill-form'
])

const updateForm = (field, value) => {
  emit('update:skill-form', { ...props.skillForm, [field]: value })
}
</script>
