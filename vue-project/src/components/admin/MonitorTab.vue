<template>
  <div>
    <!-- ========== 对话详情视图（fallback） ========== -->
    <div v-if="view === 'conversation-detail'">
      <div style="margin-bottom:12px;">
        <button class="mo-back-btn" @click="view = 'overview'">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"></path></svg>
          返回监控面板
        </button>
      </div>
      <div v-if="detailLoading" class="mo-empty">加载中...</div>
      <div v-else-if="conversationDetail">
        <div class="mo-detail-header">
          <div class="mo-detail-title">{{ conversationDetail.title || '无标题' }}</div>
          <div class="mo-detail-meta">
            用户：{{ conversationDetail.full_name || conversationDetail.username }} ·
            智能体：{{ conversationDetail.agent_name || '默认' }} ·
            {{ formatTime(conversationDetail.created_at) }}
          </div>
        </div>
        <div class="monitor-messages">
          <div v-for="msg in conversationDetail.messages" :key="msg.id" class="monitor-msg-pair">
            <div v-if="msg.user_message" class="monitor-msg monitor-msg-user">
              <div class="monitor-msg-avatar monitor-avatar-user">U</div>
              <div class="monitor-msg-content">{{ msg.user_message }}</div>
            </div>
            <div v-if="msg.assistant_message" class="monitor-msg monitor-msg-assistant">
              <div class="monitor-msg-avatar monitor-avatar-assistant">A</div>
              <div class="monitor-msg-content" v-html="renderMarkdown(msg.assistant_message)"></div>
              <div v-if="msg.feedback_type" class="monitor-msg-feedback">
                <span v-if="msg.feedback_type === 1" style="color:#22c55e;">&#128077;</span>
                <span v-else-if="msg.feedback_type === -1" style="color:#ef4444;">&#128078;</span>
                <span v-if="msg.feedback_text" style="color:var(--text-tertiary);font-style:italic;">{{ msg.feedback_text }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ========== 概览视图 ========== -->
    <div v-else>
      <div v-if="loading" class="mo-empty">加载中...</div>
      <template v-else>

        <!-- ═══ 顶部指标卡片 ═══ -->
        <div class="mo-kpi-row">
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-purple">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.today_conversations || 0 }}</div>
              <div class="mo-kpi-label">今日对话</div>
            </div>
          </div>
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-blue">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"></path></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.today_messages || 0 }}</div>
              <div class="mo-kpi-label">今日消息</div>
            </div>
          </div>
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-green">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.today_active_users || 0 }}</div>
              <div class="mo-kpi-label">今日活跃</div>
            </div>
          </div>
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-amber">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.approval_rate || 0 }}<span class="mo-kpi-unit">%</span></div>
              <div class="mo-kpi-label">好评率</div>
            </div>
          </div>
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-cyan">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect><line x1="8" y1="21" x2="16" y2="21"></line><line x1="12" y1="17" x2="12" y2="21"></line></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.total_conversations || 0 }}</div>
              <div class="mo-kpi-label">累计对话</div>
            </div>
          </div>
          <div class="mo-kpi-card">
            <div class="mo-kpi-icon mo-kpi-pink">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="8.5" cy="7" r="4"></circle></svg>
            </div>
            <div class="mo-kpi-body">
              <div class="mo-kpi-value">{{ overview.total_users || 0 }}</div>
              <div class="mo-kpi-label">用户数</div>
            </div>
          </div>
        </div>

        <!-- ═══ 中部三栏：反馈 / 用户排行 / 智能体排行 ═══ -->
        <div class="mo-grid-3">

          <!-- 反馈总览 -->
          <div class="mo-panel">
            <div class="mo-panel-header">
              <h3 class="mo-panel-title">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"></path><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>
                反馈总览
              </h3>
            </div>
            <div class="mo-feedback-summary">
              <div class="mo-fb-stat">
                <span class="mo-fb-num mo-fb-green">{{ overview.total_likes || 0 }}</span>
                <span class="mo-fb-label">好评</span>
              </div>
              <div class="mo-fb-divider"></div>
              <div class="mo-fb-stat">
                <span class="mo-fb-num mo-fb-red">{{ overview.total_dislikes || 0 }}</span>
                <span class="mo-fb-label">差评</span>
              </div>
              <div class="mo-fb-divider"></div>
              <div class="mo-fb-stat">
                <div class="mo-fb-rate-ring">
                  <svg viewBox="0 0 36 36" class="mo-rate-svg">
                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="var(--border-light)" stroke-width="3"/>
                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="var(--success)" stroke-width="3" :stroke-dasharray="`${overview.approval_rate || 0}, 100`" stroke-linecap="round"/>
                  </svg>
                  <span class="mo-rate-text">{{ overview.approval_rate || 0 }}%</span>
                </div>
              </div>
            </div>
            <div v-if="overview.recent_dislikes && overview.recent_dislikes.length > 0" class="mo-dislike-section">
              <div class="mo-sub-title">最近差评</div>
              <div class="mo-dislike-list">
                <div
                  v-for="(item, idx) in overview.recent_dislikes"
                  :key="idx"
                  class="mo-dislike-item"
                  @click="viewInChat({ id: item.conversation_id, user_id: item.user_id })"
                >
                  <div class="mo-dislike-top">
                    <span class="mo-dislike-badge">&#128078;</span>
                    <span class="mo-dislike-user">{{ item.full_name || item.username }}</span>
                    <span class="mo-dislike-time">{{ formatTimeShort(item.created_at) }}</span>
                  </div>
                  <div class="mo-dislike-text">{{ item.feedback_text || '无描述' }}</div>
                  <div v-if="item.message_preview" class="mo-dislike-preview">{{ item.message_preview }}</div>
                </div>
              </div>
            </div>
            <div v-else class="mo-empty-sm">暂无负面反馈</div>
          </div>

          <!-- 用户排行 -->
          <div class="mo-panel">
            <div class="mo-panel-header">
              <h3 class="mo-panel-title">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
                用户排行
              </h3>
            </div>
            <div v-if="!overview.user_stats || overview.user_stats.length === 0" class="mo-empty-sm">暂无数据</div>
            <div v-else class="mo-rank-list">
              <div
                v-for="(u, idx) in overview.user_stats.slice(0, 10)"
                :key="u.user_id"
                class="mo-rank-item"
                @click="filterByUser(u.user_id, u.full_name || u.username)"
              >
                <span class="mo-rank-num" :class="{ 'mo-rank-top': idx < 3 }">{{ idx + 1 }}</span>
                <div class="mo-rank-avatar">{{ (u.full_name || u.username || 'U').charAt(0).toUpperCase() }}</div>
                <div class="mo-rank-info">
                  <div class="mo-rank-name">{{ u.full_name || u.username }}</div>
                  <div class="mo-rank-meta">本月 {{ u.month_count }} · 总计 {{ u.total_count }}</div>
                </div>
                <div class="mo-rank-bar-wrap">
                  <div class="mo-rank-bar" :style="{ width: userBarWidth(u.total_count) }"></div>
                </div>
                <div class="mo-rank-count-wrap">
                  <span class="mo-rank-count">{{ u.today_count }}</span>
                  <span class="mo-rank-count-label">今日</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 智能体排行 -->
          <div class="mo-panel">
            <div class="mo-panel-header">
              <h3 class="mo-panel-title">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"></path><path d="M6 21v-2a6 6 0 0 1 12 0v2"></path></svg>
                智能体排行
              </h3>
            </div>
            <div v-if="!overview.agent_stats || overview.agent_stats.length === 0" class="mo-empty-sm">暂无数据</div>
            <div v-else class="mo-rank-list">
              <div
                v-for="(a, idx) in overview.agent_stats.slice(0, 10)"
                :key="a.id"
                class="mo-rank-item"
                @click="filterByAgent(a.id, a.name)"
              >
                <span class="mo-rank-num" :class="{ 'mo-rank-top': idx < 3 }">{{ idx + 1 }}</span>
                <div class="mo-rank-agent-icon">{{ a.icon || '🤖' }}</div>
                <div class="mo-rank-info">
                  <div class="mo-rank-name">{{ a.name }}</div>
                  <div class="mo-rank-meta">{{ a.user_count }} 用户 · 本月 {{ a.month_count }}</div>
                </div>
                <div class="mo-rank-bar-wrap">
                  <div class="mo-rank-bar mo-rank-bar-blue" :style="{ width: agentBarWidth(a.total_count) }"></div>
                </div>
                <div class="mo-rank-count-wrap">
                  <span class="mo-rank-count">{{ a.total_count }}</span>
                  <span class="mo-rank-count-label">总计</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ═══ 对话明细 ═══ -->
        <div class="mo-panel" style="margin-top:20px;">
          <div class="mo-panel-header">
            <h3 class="mo-panel-title">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
              对话明细
            </h3>
            <div class="mo-filters">
              <select v-model="filters.user_id" class="mo-select" @change="loadConversations">
                <option :value="null">全部用户</option>
                <option v-for="u in overview.user_stats" :key="u.user_id" :value="u.user_id">
                  {{ u.full_name || u.username }}
                </option>
              </select>
              <select v-model="filters.agent_id" class="mo-select" @change="loadConversations">
                <option :value="null">全部智能体</option>
                <option v-for="a in overview.agent_stats" :key="a.id" :value="a.id">
                  {{ a.icon || '🤖' }} {{ a.name }}
                </option>
              </select>
              <input type="date" v-model="filters.date_from" class="mo-select" @change="loadConversations" />
              <input type="date" v-model="filters.date_to" class="mo-select" @change="loadConversations" />
              <button v-if="hasActiveFilter" class="mo-reset-btn" @click="resetFilters">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"></path></svg>
                重置
              </button>
            </div>
          </div>
          <div v-if="convLoading" class="mo-empty">加载中...</div>
          <div v-else-if="conversations.length === 0" class="mo-empty">暂无数据</div>
          <template v-else>
            <div class="mo-table-wrap">
              <table class="mo-table">
                <thead>
                  <tr>
                    <th>标题</th>
                    <th>用户</th>
                    <th>智能体</th>
                    <th>消息</th>
                    <th>时间</th>
                    <th>反馈</th>
                    <th style="width:64px;"></th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="c in conversations" :key="c.id" @click="viewInChat(c)" class="mo-table-row-clickable">
                    <td class="mo-td-title">{{ c.title || '无标题' }}</td>
                    <td>
                      <div class="mo-user-cell">
                        <span class="mo-user-dot">{{ (c.full_name || c.username || 'U').charAt(0).toUpperCase() }}</span>
                        {{ c.full_name || c.username }}
                      </div>
                    </td>
                    <td>{{ c.agent_name || '默认' }}</td>
                    <td>{{ c.message_count }}</td>
                    <td class="mo-td-time">{{ formatTimeShort(c.created_at) }}</td>
                    <td>
                      <span v-if="c.like_count" class="mo-badge mo-badge-green">&#128077; {{ c.like_count }}</span>
                      <span v-if="c.dislike_count" class="mo-badge mo-badge-red">&#128078; {{ c.dislike_count }}</span>
                      <span v-if="!c.like_count && !c.dislike_count" class="mo-text-muted">-</span>
                    </td>
                    <td>
                      <button class="mo-view-btn" @click.stop="viewInChat(c)">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="mo-pagination">
              <button class="mo-page-btn" :disabled="convPage <= 1" @click="convPage--; loadConversations()">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"></polyline></svg>
              </button>
              <span class="mo-page-info">{{ convPage }} / {{ Math.ceil(convTotal / convPageSize) || 1 }}</span>
              <button class="mo-page-btn" :disabled="convPage >= Math.ceil(convTotal / convPageSize)" @click="convPage++; loadConversations()">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"></polyline></svg>
              </button>
              <span class="mo-page-total">共 {{ convTotal }} 条</span>
            </div>
          </template>
        </div>

      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { marked } from 'marked'
import api from '../../api/index.js'

const emit = defineEmits(['error'])
const router = useRouter()
const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback

const view = ref('overview')
const loading = ref(false)
const overview = ref({})

// 对话列表
const conversations = ref([])
const convLoading = ref(false)
const convPage = ref(1)
const convPageSize = ref(20)
const convTotal = ref(0)
const filters = ref({ user_id: null, agent_id: null, date_from: '', date_to: '' })

// 对话详情
const conversationDetail = ref(null)
const detailLoading = ref(false)

const hasActiveFilter = computed(() => {
  return filters.value.user_id || filters.value.agent_id || filters.value.date_from || filters.value.date_to
})

const formatTime = (t) => {
  if (!t) return '-'
  const d = new Date(t)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const formatTimeShort = (t) => {
  if (!t) return '-'
  const d = new Date(t)
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  if (d.toDateString() === now.toDateString()) {
    return `${pad(d.getHours())}:${pad(d.getMinutes())}`
  }
  return `${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const renderMarkdown = (text) => {
  if (!text) return ''
  try { return marked(text) } catch { return text }
}

// 排行条宽度计算
const userBarWidth = (count) => {
  const max = Math.max(...(overview.value.user_stats || []).map(u => u.total_count), 1)
  return Math.round(count / max * 100) + '%'
}

const agentBarWidth = (count) => {
  const max = Math.max(...(overview.value.agent_stats || []).map(a => a.total_count), 1)
  return Math.round(count / max * 100) + '%'
}

const loadOverview = async () => {
  loading.value = true
  try {
    const res = await api.get('/admin/monitor/overview')
    overview.value = res.data
  } catch (e) {
    console.error('加载监控概览失败', e)
    emit('error', getErrorMessage(e, '加载监控概览失败'))
  } finally {
    loading.value = false
  }
}

const loadConversations = async () => {
  convLoading.value = true
  try {
    const params = { page: convPage.value, page_size: convPageSize.value }
    if (filters.value.user_id) params.filter_user_id = filters.value.user_id
    if (filters.value.agent_id) params.agent_id = filters.value.agent_id
    if (filters.value.date_from) params.date_from = filters.value.date_from
    if (filters.value.date_to) params.date_to = filters.value.date_to
    const res = await api.get('/admin/monitor/conversations', { params })
    conversations.value = res.data.conversations || []
    convTotal.value = res.data.total || 0
  } catch (e) {
    console.error('加载对话列表失败', e)
    emit('error', getErrorMessage(e, '加载对话列表失败'))
  } finally {
    convLoading.value = false
  }
}

const viewInChat = (conv) => {
  const userId = conv.user_id || conv.userId
  if (!userId) {
    openConversationDetail(conv.id)
    return
  }
  router.push({ path: '/', query: { admin_view: '1', view_user_id: String(userId), conversation_id: String(conv.id) } })
}

const openConversationDetail = async (id) => {
  detailLoading.value = true
  view.value = 'conversation-detail'
  try {
    const res = await api.get(`/admin/monitor/conversations/${id}/detail`)
    conversationDetail.value = res.data
  } catch (e) {
    console.error('加载对话详情失败', e)
    emit('error', getErrorMessage(e, '加载对话详情失败'))
  } finally {
    detailLoading.value = false
  }
}

const filterByUser = (userId) => {
  filters.value.user_id = userId
  filters.value.agent_id = null
  convPage.value = 1
  loadConversations()
  document.querySelector('.mo-table-wrap')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

const filterByAgent = (agentId) => {
  filters.value.agent_id = agentId
  filters.value.user_id = null
  convPage.value = 1
  loadConversations()
  document.querySelector('.mo-table-wrap')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

const resetFilters = () => {
  filters.value = { user_id: null, agent_id: null, date_from: '', date_to: '' }
  convPage.value = 1
  loadConversations()
}

onMounted(() => {
  loadOverview()
  loadConversations()
})
</script>

<style scoped>
/* ═══════════════════════════════════
   Monitor Dashboard — Modern Redesign
   ═══════════════════════════════════ */

/* ── KPI Cards Row ── */
.mo-kpi-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 14px;
  margin-bottom: 20px;
}

.mo-kpi-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 16px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
  transition: box-shadow var(--t-fast), transform var(--t-fast);
}

.mo-kpi-card:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.mo-kpi-icon {
  width: 42px;
  height: 42px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.mo-kpi-purple { background: rgba(124,58,237,0.1); color: #7c3aed; }
.mo-kpi-blue   { background: rgba(59,130,246,0.1); color: #3b82f6; }
.mo-kpi-green  { background: rgba(16,185,129,0.1); color: #10b981; }
.mo-kpi-amber  { background: rgba(245,158,11,0.1); color: #f59e0b; }
.mo-kpi-cyan   { background: rgba(6,182,212,0.1);  color: #06b6d4; }
.mo-kpi-pink   { background: rgba(236,72,153,0.1); color: #ec4899; }

.mo-kpi-body { min-width: 0; }

.mo-kpi-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.mo-kpi-unit {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-tertiary);
  margin-left: 1px;
}

.mo-kpi-label {
  font-size: 12px;
  color: var(--text-tertiary);
  margin-top: 2px;
  font-weight: 500;
}

/* ── 3-Column Grid ── */
.mo-grid-3 {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
}

/* ── Panel (shared card) ── */
.mo-panel {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
  overflow: hidden;
}

.mo-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 12px;
  flex-wrap: wrap;
  gap: 10px;
}

.mo-panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  white-space: nowrap;
}

.mo-panel-title svg { color: var(--text-tertiary); flex-shrink: 0; }

/* ── Feedback Summary ── */
.mo-feedback-summary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 24px;
  padding: 12px 18px 16px;
}

.mo-fb-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.mo-fb-num {
  font-size: 26px;
  font-weight: 700;
  line-height: 1;
}

.mo-fb-green { color: #22c55e; }
.mo-fb-red   { color: #ef4444; }

.mo-fb-label {
  font-size: 11px;
  color: var(--text-tertiary);
  font-weight: 500;
}

.mo-fb-divider {
  width: 1px;
  height: 36px;
  background: var(--border-light);
}

.mo-fb-rate-ring {
  position: relative;
  width: 52px;
  height: 52px;
}

.mo-rate-svg {
  width: 52px;
  height: 52px;
  transform: rotate(-90deg);
}

.mo-rate-text {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: var(--text-primary);
}

/* ── Dislike Section ── */
.mo-dislike-section {
  border-top: 1px solid var(--border-light);
  padding: 12px 18px 14px;
}

.mo-sub-title {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 8px;
}

.mo-dislike-list {
  max-height: 240px;
  overflow-y: auto;
}

.mo-dislike-item {
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--t-fast);
  margin-bottom: 2px;
}

.mo-dislike-item:hover { background: var(--bg-muted); }

.mo-dislike-top {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
}

.mo-dislike-badge { font-size: 12px; }

.mo-dislike-user {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
}

.mo-dislike-time {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
}

.mo-dislike-text {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.4;
}

.mo-dislike-preview {
  font-size: 11px;
  color: var(--text-tertiary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 2px;
}

/* ── Rank List (shared: users & agents) ── */
.mo-rank-list {
  padding: 0 12px 14px;
  max-height: 380px;
  overflow-y: auto;
}

.mo-rank-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 8px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--t-fast);
}

.mo-rank-item:hover { background: var(--bg-muted); }

.mo-rank-num {
  width: 20px;
  font-size: 12px;
  font-weight: 700;
  color: var(--text-tertiary);
  text-align: center;
  flex-shrink: 0;
}

.mo-rank-num.mo-rank-top { color: var(--primary); }

.mo-rank-avatar {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-full);
  background: var(--gradient-primary);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.mo-rank-agent-icon {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-md);
  background: var(--bg-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex-shrink: 0;
}

.mo-rank-info {
  flex: 1;
  min-width: 0;
}

.mo-rank-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.mo-rank-meta {
  font-size: 11px;
  color: var(--text-tertiary);
}

.mo-rank-bar-wrap {
  width: 48px;
  height: 6px;
  background: var(--bg-muted);
  border-radius: 3px;
  overflow: hidden;
  flex-shrink: 0;
}

.mo-rank-bar {
  height: 100%;
  background: var(--gradient-primary);
  border-radius: 3px;
  transition: width 0.4s ease;
}

.mo-rank-bar-blue {
  background: var(--gradient-accent);
}

.mo-rank-count-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  min-width: 32px;
  flex-shrink: 0;
}

.mo-rank-count {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  line-height: 1;
}

.mo-rank-count-label {
  font-size: 10px;
  color: var(--text-tertiary);
  margin-top: 2px;
}

/* ── Filters ── */
.mo-filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.mo-select {
  padding: 5px 10px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 12px;
  font-family: var(--font-sans);
  outline: none;
  transition: border-color var(--t-fast);
}

.mo-select:focus { border-color: var(--primary); }

.mo-reset-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--text-tertiary);
  font-size: 12px;
  font-family: var(--font-sans);
  cursor: pointer;
  transition: all var(--t-fast);
}

.mo-reset-btn:hover {
  color: var(--danger);
  border-color: var(--danger);
  background: var(--danger-light);
}

/* ── Table ── */
.mo-table-wrap {
  overflow-x: auto;
}

.mo-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.mo-table th {
  padding: 10px 14px;
  text-align: left;
  font-weight: 600;
  font-size: 11px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid var(--border-light);
  background: var(--bg-muted);
  white-space: nowrap;
}

.mo-table td {
  padding: 10px 14px;
  border-bottom: 1px solid var(--border-light);
  color: var(--text-secondary);
  white-space: nowrap;
}

.mo-table-row-clickable { cursor: pointer; transition: background var(--t-fast); }
.mo-table-row-clickable:hover { background: var(--bg-muted); }

.mo-td-title {
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--text-primary) !important;
  font-weight: 500;
}

.mo-td-time { font-size: 12px; color: var(--text-tertiary) !important; }

.mo-user-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}

.mo-user-dot {
  width: 22px;
  height: 22px;
  border-radius: var(--radius-full);
  background: var(--gradient-primary);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 600;
  flex-shrink: 0;
}

.mo-badge {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  font-size: 11px;
  font-weight: 500;
}

.mo-badge-green { background: var(--success-light); color: #16a34a; }
.mo-badge-red   { background: var(--danger-light);  color: #dc2626; }

.mo-view-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--text-tertiary);
  cursor: pointer;
  transition: all var(--t-fast);
}

.mo-view-btn:hover {
  color: var(--primary);
  border-color: var(--primary-100);
  background: var(--primary-50);
}

.mo-text-muted { color: var(--text-tertiary); font-size: 12px; }

/* ── Pagination ── */
.mo-pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 14px 18px;
  border-top: 1px solid var(--border-light);
}

.mo-page-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--t-fast);
}

.mo-page-btn:hover:not(:disabled) {
  color: var(--primary);
  border-color: var(--primary-100);
}

.mo-page-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.mo-page-info {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  min-width: 48px;
  text-align: center;
}

.mo-page-total {
  font-size: 12px;
  color: var(--text-tertiary);
  margin-left: 8px;
}

/* ── Shared utilities ── */
.mo-empty {
  text-align: center;
  padding: 48px 20px;
  color: var(--text-tertiary);
  font-size: 13px;
}

.mo-empty-sm {
  text-align: center;
  padding: 20px 16px;
  color: var(--text-tertiary);
  font-size: 12px;
}

.mo-back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 13px;
  font-family: var(--font-sans);
  cursor: pointer;
  transition: all var(--t-fast);
}

.mo-back-btn:hover {
  color: var(--primary);
  border-color: var(--primary-100);
}

.mo-detail-header {
  padding: 14px 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  margin-bottom: 16px;
}

.mo-detail-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.mo-detail-meta {
  font-size: 12px;
  color: var(--text-tertiary);
}

/* ── Message Detail (reuse old styles) ── */
.monitor-messages { max-height: 600px; overflow-y: auto; }
.monitor-msg-pair { margin-bottom: 12px; }
.monitor-msg { display: flex; gap: 10px; margin-bottom: 8px; align-items: flex-start; }
.monitor-msg-avatar { width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; flex-shrink: 0; }
.monitor-avatar-user { background: var(--primary); color: #fff; }
.monitor-avatar-assistant { background: var(--bg-muted); color: var(--text-primary); border: 1px solid var(--border-light); }
.monitor-msg-content { flex: 1; font-size: 13px; line-height: 1.6; color: var(--text-primary); word-break: break-word; padding: 8px 12px; border-radius: 8px; background: var(--bg-surface); border: 1px solid var(--border-light); }
.monitor-msg-content :deep(pre) { background: var(--bg-muted); padding: 8px; border-radius: 4px; overflow-x: auto; font-size: 12px; }
.monitor-msg-content :deep(code) { font-size: 12px; }
.monitor-msg-user .monitor-msg-content { background: var(--primary); color: #fff; border-color: transparent; }
.monitor-msg-feedback { display: flex; align-items: center; gap: 6px; margin-top: 4px; font-size: 12px; }

/* ── Responsive ── */
@media (max-width: 1200px) {
  .mo-kpi-row { grid-template-columns: repeat(3, 1fr); }
  .mo-grid-3 { grid-template-columns: 1fr; }
}

@media (max-width: 767px) {
  .mo-kpi-row { grid-template-columns: repeat(2, 1fr); gap: 8px; }
  .mo-kpi-card { padding: 12px; gap: 10px; }
  .mo-kpi-icon { width: 36px; height: 36px; }
  .mo-kpi-value { font-size: 20px; }
  .mo-filters { flex-direction: column; align-items: stretch; }
}
</style>
