<!--
  ⚠️ 已废弃 — 此文件未被路由或任何组件引用，不会被加载。
  当前聊天页面的入口是 ChatLayout.vue（路由 "/" 指向它），
  实际聊天区域由 components/ChatArea.vue 渲染。
  保留此文件仅作历史参考，请勿在此文件上做新功能开发。
-->
<template>
  <div>
    <!-- 登录区域 -->
    <div v-if="!isLoggedIn" class="login-section">
      <div class="login-card">
        <h2 class="login-title">
          <span v-if="TEXTS.app.loginTitle.icon" class="login-title-icon">
            <img v-if="TEXTS.app.loginTitle.icon.startsWith('/')" :src="TEXTS.app.loginTitle.icon" :alt="TEXTS.app.brand" />
            <span v-else>{{ TEXTS.app.loginTitle.icon }}</span>
          </span>
          <span class="login-title-text">{{ TEXTS.app.loginTitle.text }}</span>
        </h2>
        <div class="form-group">
          <label for="username">用户名</label>
          <input type="text" id="username" v-model="username" placeholder="请输入用户名">
        </div>
        <div class="form-group">
          <label for="password">密码</label>
          <input type="password" id="password" v-model="password" placeholder="请输入密码">
        </div>
        <button class="login-btn" @click="login">登录</button>
      </div>
    </div>

    <!-- 聊天区域 -->
    <div v-else class="container">
      <!-- 移动端侧边栏遮罩 -->
      <div
        class="sidebar-backdrop"
        :class="{ visible: sidebarOpen }"
        @click="sidebarOpen = false"
      ></div>
      <!-- 左侧边栏 -->
      <div class="sidebar" :class="{ 'sidebar-open': sidebarOpen }">
        <div class="sidebar-header" style="text-align: center;">
          <div class="brand-logo" style="text-align: center;">
            <img src="/wy-agent-logo.svg" :alt="TEXTS.app.brand" style="height: 32px; width: auto; margin-bottom: 8px;">
          </div>
          <h2>{{ TEXTS.app.title }}</h2>
        </div>
        
         <div class="conversation-controls">
           <div class="new-conversation-text" @click="handleNewConversation">
             + New question
           </div>
         </div>
        
        <!-- 搜索框 -->
        <div class="sidebar-search-box">
          <div class="search-input-wrapper">
            <input
              type="text"
              v-model="searchQuery"
              @input="searchConversations"
              placeholder="🔍 搜索历史对话..."
              class="sidebar-search-input"
            />
            <button
              v-if="searchQuery"
              @click="clearSearch"
              class="clear-search-btn"
              title="清除搜索"
            >
              ✕
            </button>
          </div>
        </div>
        
        <div class="conversation-list" id="conversationList">
          <div
            v-for="conv in (searchQuery ? searchResults : chatStore.conversations)"
            :key="conv.id"
            class="conversation-item"
            :class="{ active: conv.id === chatStore.currentConversationId }"
            @click="searchQuery ? selectSearchResult(conv) : selectConversation(conv.id, conv.title)"
          >
            <div class="conversation-content">
              <span class="conversation-agent-icon">{{ conv.agent_icon || '💬' }}</span>
              <div class="conversation-text-info">
                <div class="conversation-title">{{ conv.title }}</div>
                <div v-if="conv.agent_name" class="conversation-agent-name">{{ conv.agent_name }}</div>
              </div>
            </div>
            <button
              class="delete-conversation-btn"
              @click.stop="deleteConversation(conv.id)"
              title="删除会话"
            >
              <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
              </svg>
            </button>
          </div>
        </div>
        
        <div class="sidebar-footer">
          <div class="status-indicator">
            <div class="status-dot"></div>
            <span class="status-text">Connected</span>
          </div>
          <div class="user-profile">
            <div class="user-avatar">{{ authStore.username ? authStore.username.charAt(0).toUpperCase() : 'U' }}</div>
            <div class="user-info">
              <div class="user-name">{{ authStore.username }}</div>
            </div>
          </div>
          <div class="divider"></div>
          <a href="#" class="signout-btn" @click="logout">
            Sign out
            <svg class="w-3.5 h-3.5" xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="currentColor" viewBox="0 0 16 16" style="margin-left: 12px; vertical-align: middle;">
              <path fill-rule="evenodd" d="M10 3.5a.5.5 0 0 0-.5-.5h-8a.5.5 0 0 0-.5.5v9a.5.5 0 0 0 .5.5h8a.5.5 0 0 0 .5-.5v-2a.5.5 0 0 1 1 0v2A1.5 1.5 0 0 1 9.5 14h-8A1.5 1.5 0 0 1 0 12.5v-9A1.5 1.5 0 0 1 1.5 2h8A1.5 1.5 0 0 1 11 3.5v2a.5.5 0 0 1-1 0v-2z"></path>
              <path fill-rule="evenodd" d="M4.146 8.354a.5.5 0 0 1 0-.708l3-3a.5.5 0 1 1 .708.708L5.707 7.5H14.5a.5.5 0 0 1 0 1H5.707l2.147 2.146a.5.5 0 0 1-.708.708l-3-3z"></path>
            </svg>
          </a>
        </div>
      </div>
      
      <!-- 右侧主对话区域 -->
      <div class="main-chat">
        <div class="chat-header">
          <button class="sidebar-toggle-btn" @click="sidebarOpen = !sidebarOpen" aria-label="Toggle sidebar">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="3" y1="6" x2="21" y2="6"></line>
              <line x1="3" y1="12" x2="21" y2="12"></line>
              <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
          </button>
          <div class="chat-header-left">
            <span v-if="currentConversationAgent" class="header-agent-badge">
              <span class="header-agent-icon">{{ currentConversationAgent.icon || '🤖' }}</span>
              <span class="header-agent-name">{{ currentConversationAgent.name }}</span>
            </span>
            <div class="chat-title" id="currentChatTitle">{{ currentChatTitle }}</div>
          </div>
          <div class="chat-header-actions">
            <!-- 智能体选择下拉（右上角） -->
            <div class="prompt-management-dropdown" ref="agentDropdownRef">
              <button class="prompt-dropdown-btn" @click.stop="toggleAgentDropdown">
                <span style="font-size:16px;">{{ currentConversationAgent ? (currentConversationAgent.icon || '🤖') : (defaultAgentProfile ? (defaultAgentProfile.icon || '🤖') : '🤖') }}</span>
                <span class="prompt-current-name">{{ currentConversationAgent ? currentConversationAgent.name : (defaultAgentProfile ? defaultAgentProfile.name : '选择智能体') }}</span>
                <span v-if="currentConversationAgent" class="prompt-current-badge">当前</span>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="dropdown-arrow" :class="{ 'rotate': showAgentDropdown }">
                  <path d="M6 9l6 6 6-6"></path>
                </svg>
              </button>
              <div v-if="showAgentDropdown" class="dropdown-backdrop-mobile" @click="showAgentDropdown = false"></div>
              <div v-if="showAgentDropdown" class="prompt-dropdown-menu" @click.stop>
                  <div class="prompt-dropdown-header">
                    <span>选择智能体</span>
                  </div>
                  <div class="prompt-dropdown-divider"></div>
                  <div v-if="activeAgentProfiles.length === 0" class="prompt-dropdown-empty">
                    暂无可用智能体
                  </div>
                  <div v-else>
                    <div
                      v-for="profile in activeAgentProfiles"
                      :key="profile.id"
                      class="prompt-dropdown-item"
                      :class="{ 'active': currentConversationAgent && currentConversationAgent.id === profile.id }"
                      @click="selectAgentFromDropdown(profile.id)"
                    >
                      <div class="prompt-item-content">
                        <span style="font-size:18px;margin-right:6px;">{{ profile.icon || '🤖' }}</span>
                        <div class="prompt-item-text">
                          <span class="prompt-item-name">
                            {{ profile.name }}
                            <span v-if="profile.is_default" class="prompt-default-badge">默认</span>
                          </span>
                          <span v-if="profile.description" class="prompt-item-status">{{ profile.description }}</span>
                        </div>
                      </div>
                      <svg v-if="currentConversationAgent && currentConversationAgent.id === profile.id" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="prompt-check-icon">
                        <path d="M20 6L9 17l-5-5"></path>
                      </svg>
                    </div>
                  </div>
              </div>
            </div>
            <!-- 提示词选择下拉菜单（右上角） -->
            <div class="prompt-management-dropdown" ref="promptDropdownRef">
            <button class="prompt-dropdown-btn" @click.stop="togglePromptDropdown">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                <path d="M2 17l10 5 10-5"></path>
                <path d="M2 12l10 5 10-5"></path>
              </svg>
              <span class="prompt-current-name">{{ currentPromptName || '选择提示词' }}</span>
              <span v-if="currentPromptName" class="prompt-current-badge">当前</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="dropdown-arrow" :class="{ 'rotate': showPromptDropdown }">
                <path d="M6 9l6 6 6-6"></path>
              </svg>
            </button>
            <div v-if="showPromptDropdown" class="dropdown-backdrop-mobile" @click="showPromptDropdown = false"></div>
            <div v-if="showPromptDropdown" class="prompt-dropdown-menu" @click.stop>
              <div class="prompt-dropdown-header">
                <span>选择提示词</span>
                <button class="prompt-manage-btn" @click="openPromptEditor('my')" title="管理提示词">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                  </svg>
                </button>
              </div>
              <div class="prompt-dropdown-divider"></div>

              <!-- 系统提示词部分 -->
              <div v-if="filteredSystemPrompts.length > 0" class="prompt-section">
                <div class="prompt-section-title">系统提示词</div>
                <div
                  v-for="prompt in filteredSystemPrompts"
                  :key="`system-${prompt.id}`"
                  class="prompt-dropdown-item"
                  :class="{ 'active': currentUserPromptId === prompt.id }"
                  @click="selectPrompt(prompt.id)"
                >
                  <div class="prompt-item-content">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                      <polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline>
                      <line x1="12" y1="22.08" x2="12" y2="12"></line>
                    </svg>
                    <div class="prompt-item-text">
                      <span class="prompt-item-name">
                        {{ prompt.name }}
                        <span v-if="prompt.is_default" class="prompt-default-badge">默认</span>
                        <span v-if="authStore.userRole === 'admin' && !prompt.is_active" class="prompt-disabled-badge">已禁用</span>
                      </span>
                      <span v-if="currentUserPromptId === prompt.id" class="prompt-item-status">正在使用</span>
                    </div>
                  </div>
                  <div class="prompt-item-actions">
                    <button
                      v-if="authStore.userRole === 'admin'"
                      class="prompt-edit-btn"
                      @click.stop="editSystemPrompt(prompt)"
                      title="编辑"
                    >
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                        <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                      </svg>
                    </button>
                    <svg v-if="currentUserPromptId === prompt.id" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" class="prompt-check-icon">
                      <path d="M20 6L9 17l-5-5"></path>
                    </svg>
                  </div>
                </div>
              </div>

              <!-- 我的提示词部分 -->
              <div v-if="myPrompts.length > 0" class="prompt-section">
                <div class="prompt-section-title">我的提示词</div>
                <div
                  v-for="prompt in myPrompts"
                  :key="`my-${prompt.id}`"
                  class="prompt-dropdown-item"
                  :class="{ 'active': currentUserPromptId === prompt.id }"
                  @click="selectPrompt(prompt.id)"
                >
                  <div class="prompt-item-content">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                      <circle cx="12" cy="7" r="4"></circle>
                    </svg>
                    <div class="prompt-item-text">
                      <span class="prompt-item-name">{{ prompt.name }}</span>
                      <span v-if="currentUserPromptId === prompt.id" class="prompt-item-status">正在使用</span>
                    </div>
                  </div>
                  <div class="prompt-item-actions">
                    <button
                      class="prompt-edit-btn"
                      @click.stop="editMyPrompt(prompt)"
                      title="编辑"
                    >
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                        <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                      </svg>
                    </button>
                    <svg v-if="currentUserPromptId === prompt.id" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" class="prompt-check-icon">
                      <path d="M20 6L9 17l-5-5"></path>
                    </svg>
                  </div>
                </div>
              </div>

              <!-- 用户提示词部分（管理员可见） -->
              <div v-if="authStore.userRole === 'admin' && allUserPrompts.length > 0" class="prompt-section">
                <div class="prompt-section-title">用户提示词</div>
                <div
                  v-for="prompt in allUserPrompts"
                  :key="`user-${prompt.id}`"
                  class="prompt-dropdown-item"
                  :class="{ 'active': currentUserPromptId === prompt.id }"
                  @click="selectPrompt(prompt.id)"
                >
                  <div class="prompt-item-content">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                      <circle cx="12" cy="7" r="4"></circle>
                    </svg>
                    <div class="prompt-item-text">
                      <span class="prompt-item-name">
                        {{ prompt.name }}
                        <span class="prompt-user-badge">{{ prompt.full_name || prompt.username || '未知用户' }}</span>
                      </span>
                      <span v-if="currentUserPromptId === prompt.id" class="prompt-item-status">正在使用</span>
                    </div>
                  </div>
                  <div class="prompt-item-actions">
                    <button
                      class="prompt-edit-btn"
                      @click.stop="viewUserPromptDetail(prompt)"
                      title="查看详情"
                    >
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                        <circle cx="12" cy="12" r="3"></circle>
                      </svg>
                    </button>
                    <svg v-if="currentUserPromptId === prompt.id" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" class="prompt-check-icon">
                      <path d="M20 6L9 17l-5-5"></path>
                    </svg>
                  </div>
                </div>
              </div>

              <div v-if="filteredSystemPrompts.length === 0 && myPrompts.length === 0 && (authStore.userRole !== 'admin' || allUserPrompts.length === 0)" class="prompt-dropdown-empty">
                暂无可用提示词
              </div>
            </div>
          </div>
            <!-- 管理员设置按钮 -->
            <button
              v-if="authStore.userRole === 'admin'"
              class="settings-btn"
              @click="openAdminSettings()"
              title="系统设置"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="3"></circle>
                <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
              </svg>
            </button>
          </div>
        </div>

        <div class="chat-messages" id="chatOutput" @scroll="handleChatScroll">
          <div class="welcome-message">
            <div class="welcome-icon">🧬</div>
            <div class="welcome-title">{{ TEXTS.app.welcomeTitle }}</div>
            <div class="welcome-subtitle">{{ TEXTS.app.welcomeSubtitle }}</div>
          </div>
        </div>

        <!-- 滚动到底部按钮 -->
        <Transition name="scroll-btn">
          <button
            v-show="!isNearBottom"
            class="scroll-to-bottom-btn"
            @click="scrollToBottom"
            title="滚动到最新消息"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="6 9 12 15 18 9"></polyline>
            </svg>
          </button>
        </Transition>

        <div class="message-input-area">
          <div class="input-container">
            <textarea
              id="messageInput"
              class="message-input"
              :class="{ 'input-disabled': isGenerating }"
              :placeholder="isGenerating ? '正在生成回复，请等待...' : '请输入您的追问...'"
              rows="1"
              v-model="messageInput"
              @input="autoResize"
              @keypress="handleKeyPress"
              :disabled="isGenerating"
            ></textarea>
            <button
              class="send-btn"
              :class="{ 'stop-generating': isGenerating }"
              @click="isGenerating ? stopGeneration() : sendMessage()"
              id="sendBtn"
            >
              <svg v-if="!isGenerating" width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
              </svg>
              <span v-else>停止生成</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 反馈弹窗 -->
    <Modal
      v-model:show="showFeedbackModal"
    :title="feedbackType === 1 ? '点赞反馈' : '反馈问题'"
    :icon="feedbackType === 1 ? '👍' : '💬'"
      :show-cancel="true"
      confirm-text="提交反馈"
      cancel-text="取消"
    @confirm="submitFeedback"
      @cancel="cancelFeedback"
    >
      <template #custom>
        <div class="form-group" style="margin-top: 16px;">
        <label for="feedbackText" style="display: block; margin-bottom: 8px; font-weight: 500; color: #374151;">
          {{ feedbackType === 1 ? '请描述您认为回答好的地方：' : '请描述回答存在的问题：' }}
        </label>
          <textarea
            id="feedbackText"
            v-model="feedbackText"
          :placeholder="feedbackType === 1 ? '例如：回答很清晰、分析有帮助、数据全面等…' : '例如：回答不准确、数据有误、格式问题等...'"
            rows="5"
            style="width: 100%; padding: 12px; border: 1px solid #e2e8f0; border-radius: 8px; font-size: 14px; resize: vertical; font-family: inherit;"
          ></textarea>
        </div>
      </template>
    </Modal>

    <!-- 编辑消息改为行内编辑，不再使用模态框 -->

    <!-- 系统设置模态框 (Admin) -->
    <div v-if="showAdminSettingsModal" class="admin-settings-overlay">
      <div class="admin-settings-container" @click.stop>
        <div class="admin-settings-header">
          <h2 class="admin-settings-title">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="3"></circle>
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
            </svg>
            系统设置
          </h2>
          <button class="admin-settings-close" @click="closeAdminSettings">&times;</button>
        </div>

        <!-- 设置标签页导航 -->
        <div class="admin-settings-tabs">
          <button
            class="admin-settings-tab"
            :class="{ active: settingsTab === 'users' }"
            @click="switchSettingsTab('users')"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
              <circle cx="9" cy="7" r="4"></circle>
              <path d="M23 21v-2a4 4 0 0 0-3-3.87"></path>
              <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
            </svg>
            用户管理
          </button>
          <button
            class="admin-settings-tab"
            :class="{ active: settingsTab === 'mcp' }"
            @click="switchSettingsTab('mcp')"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect>
              <rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect>
              <line x1="6" y1="6" x2="6.01" y2="6"></line>
              <line x1="6" y1="18" x2="6.01" y2="18"></line>
            </svg>
            MCP 管理
          </button>
          <button
            class="admin-settings-tab"
            :class="{ active: settingsTab === 'agents' }"
            @click="switchSettingsTab('agents')"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"></path>
              <path d="M6 21v-2a6 6 0 0 1 12 0v2"></path>
              <circle cx="12" cy="6" r="1"></circle>
            </svg>
            智能体管理
          </button>
        </div>

        <div class="admin-settings-body">

          <!-- ====== 用户管理 Tab ====== -->
          <div v-if="settingsTab === 'users'">
            <div class="tab-navigation">
              <button class="tab-button" :class="{ active: activeTab === 'users' }" @click="activeTab = 'users'">用户列表</button>
              <button class="tab-button" :class="{ active: activeTab === 'add' }" @click="activeTab = 'add'">添加用户</button>
            </div>
            <div v-if="activeTab === 'users'" class="tab-content">
              <div v-if="!userManagementStore.users || userManagementStore.users.length === 0">
                <p>加载中...</p>
              </div>
              <div v-else>
                <table class="user-table">
                  <thead>
                    <tr>
                      <th>用户名</th><th>姓名</th><th>角色</th><th>状态</th><th>日限制</th><th>今日使用</th><th>操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="user in userManagementStore.users" :key="user.id">
                      <td>{{ user.username }}</td>
                      <td>{{ user.full_name || '-' }}</td>
                      <td>
                        <span class="role-badge" :class="user.role === 'admin' ? 'role-admin' : 'role-user'">
                          {{ user.role === 'admin' ? '管理员' : '用户' }}
                        </span>
                      </td>
                      <td>
                        <span class="role-badge" :class="user.is_active ? 'role-user' : 'role-admin'">
                          {{ user.is_active ? '活跃' : '禁用' }}
                        </span>
                      </td>
                      <td><input type="number" class="limit-input" :id="`daily_${user.id}`" :value="user.daily_chat_limit" min="0" /></td>
                      <td><span class="usage-display" :id="`usage_${user.id}`">-</span></td>
                      <td>
                        <button class="action-btn update-btn" @click="updateUserLimit(user.id)" title="更新限制">更新</button>
                        <button class="action-btn delete-btn" @click="confirmDeleteUser(user.id, user.username)" :disabled="user.id === authStore.userId" title="删除用户">删除</button>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
            <div v-if="activeTab === 'add'" class="tab-content">
              <div class="add-user-section">
                <h3>添加新用户</h3>
                <form @submit.prevent="addUser" class="add-user-form">
                  <div class="form-row">
                    <div class="form-group"><label for="newUsername">用户名</label><input type="text" id="newUsername" v-model="newUser.username" required></div>
                    <div class="form-group"><label for="newPassword">密码</label><input type="password" id="newPassword" v-model="newUser.password" required></div>
                  </div>
                  <div class="form-row">
                    <div class="form-group"><label for="newFullName">姓名</label><input type="text" id="newFullName" v-model="newUser.full_name" required></div>
                    <div class="form-group">
                      <label for="newRole">角色</label>
                      <select id="newRole" v-model="newUser.role"><option value="user">普通用户</option><option value="admin">管理员</option></select>
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-group"><label for="newDailyLimit">日限制</label><input type="number" id="newDailyLimit" v-model="newUser.daily_chat_limit" min="0" required></div>
                    <div class="form-group">
                      <label for="newIsActive">状态</label>
                      <select id="newIsActive" v-model="newUser.is_active"><option :value="true">活跃</option><option :value="false">禁用</option></select>
                    </div>
                  </div>
                  <div class="form-actions">
                    <button type="submit" class="btn btn-primary" :disabled="isAddingUser">{{ isAddingUser ? '添加中...' : '添加用户' }}</button>
                    <button type="button" class="btn btn-secondary" @click="resetAddUserForm">重置</button>
                  </div>
                </form>
              </div>
            </div>
          </div>

          <!-- ====== MCP 管理 Tab ====== -->
          <div v-if="settingsTab === 'mcp'">
            <div v-if="mcpModalMode === 'list'">
              <div style="margin-bottom:12px;text-align:right;">
                <button class="mcp-action-btn mcp-btn-primary" @click="openCreateForm">+ 添加服务器</button>
              </div>
              <div v-if="mcpServers.length === 0" style="text-align:center;color:#999;padding:40px 0;">暂无 MCP 服务器配置</div>
              <table v-else class="mcp-table">
                <thead><tr><th>名称</th><th>URL</th><th>传输方式</th><th>状态</th><th>操作</th></tr></thead>
                <tbody>
                  <tr v-for="server in mcpServers" :key="server.id">
                    <td>{{ server.name }}</td>
                    <td class="mcp-url-cell">{{ server.url }}</td>
                    <td>{{ server.transport }}</td>
                    <td>
                      <span class="mcp-status-badge" :class="server.is_active ? 'mcp-status-active' : 'mcp-status-inactive'" @click="toggleMcpServerActive(server)" style="cursor:pointer;">
                        {{ server.is_active ? '启用' : '停用' }}
                      </span>
                    </td>
                    <td>
                      <div class="mcp-action-group">
                        <button class="mcp-action-btn mcp-btn-test" @click="openTestPanel(server)">测试</button>
                        <button class="mcp-action-btn mcp-btn-edit" @click="openEditForm(server)">编辑</button>
                        <button class="mcp-action-btn mcp-btn-delete" @click="deleteMcpServer(server.id)">删除</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-if="mcpModalMode === 'create' || mcpModalMode === 'edit'">
              <div style="margin-bottom:12px;">
                <button class="mcp-action-btn" @click="backToList">← 返回列表</button>
              </div>
              <div class="mcp-form-group"><label>名称 *</label><input v-model="mcpForm.name" type="text" placeholder="如: example-mcp" /></div>
              <div class="mcp-form-group"><label>URL *</label><input v-model="mcpForm.url" type="text" placeholder="如: http://localhost:8002/mcp" /></div>
              <div class="mcp-form-group">
                <label>传输方式</label>
                <select v-model="mcpForm.transport"><option value="streamable_http">Streamable HTTP</option><option value="sse">SSE</option></select>
              </div>
              <div class="mcp-form-group"><label>描述</label><textarea v-model="mcpForm.description" rows="3" placeholder="可选的描述信息"></textarea></div>
              <div style="text-align:right;margin-top:16px;">
                <button class="mcp-action-btn" @click="backToList" style="margin-right:8px;">取消</button>
                <button class="mcp-action-btn mcp-btn-primary" @click="saveMcpServer">保存</button>
              </div>
            </div>
            <div v-if="mcpModalMode === 'test' && currentMcpServer">
              <div style="margin-bottom:12px;">
                <button class="mcp-action-btn" @click="backToList">← 返回列表</button>
              </div>
              <div class="mcp-test-header">
                <div><strong>{{ currentMcpServer.name }}</strong><span style="color:#999;margin-left:8px;">{{ currentMcpServer.url }}</span></div>
                <div class="mcp-test-actions">
                  <button class="mcp-action-btn mcp-btn-test" @click="testConnection" :disabled="testStatus === 'connecting'">{{ testStatus === 'connecting' ? '连接中...' : '测试连接' }}</button>
                  <button class="mcp-action-btn mcp-btn-primary" @click="loadTools" :disabled="toolLoading">{{ toolLoading ? '加载中...' : '获取工具列表' }}</button>
                </div>
              </div>
              <div v-if="testStatus" class="mcp-test-status" :class="'mcp-test-' + testStatus">{{ testMessage }}</div>
              <div v-if="mcpTools.length > 0" class="mcp-tools-section">
                <h4 style="margin:16px 0 8px;">可用工具 ({{ mcpTools.length }})</h4>
                <div class="mcp-tools-list">
                  <div v-for="tool in mcpTools" :key="tool.name" class="mcp-tool-item" :class="{ 'mcp-tool-selected': selectedTool && selectedTool.name === tool.name }" @click="selectToolForTest(tool)">
                    <div class="mcp-tool-name">{{ tool.name }}</div>
                    <div class="mcp-tool-desc">{{ tool.description || '无描述' }}</div>
                  </div>
                </div>
              </div>
              <div v-if="selectedTool" class="mcp-tool-test-section">
                <h4 style="margin:16px 0 8px;">调用工具: {{ selectedTool.name }}</h4>
                <div v-if="selectedTool.inputSchema && selectedTool.inputSchema.properties">
                  <div v-for="(schema, paramName) in selectedTool.inputSchema.properties" :key="paramName" class="mcp-form-group">
                    <label>{{ paramName }}<span v-if="selectedTool.inputSchema.required && selectedTool.inputSchema.required.includes(paramName)" style="color:red;">*</span><span v-if="schema.type" style="color:#999;font-size:12px;margin-left:4px;">({{ schema.type }})</span></label>
                    <input v-model="toolParams[paramName]" type="text" :placeholder="schema.description || ''" />
                  </div>
                </div>
                <div style="margin-top:12px;">
                  <button class="mcp-action-btn mcp-btn-primary" @click="callTool" :disabled="toolLoading">{{ toolLoading ? '调用中...' : '调用工具' }}</button>
                </div>
              </div>
              <div v-if="toolResult" class="mcp-tool-result">
                <h4 style="margin:16px 0 8px;">调用结果</h4>
                <pre class="mcp-result-pre">{{ typeof toolResult === 'object' ? JSON.stringify(toolResult, null, 2) : toolResult }}</pre>
              </div>
            </div>
          </div>

          <!-- ====== 智能体管理 Tab ====== -->
          <div v-if="settingsTab === 'agents'">
            <div v-if="agentProfileModalMode === 'list'">
              <div style="margin-bottom:12px;text-align:right;">
                <button class="mcp-action-btn mcp-btn-primary" @click="openAgentCreateForm">+ 创建智能体</button>
              </div>
              <div v-if="agentProfiles.length === 0" style="text-align:center;color:#999;padding:40px 0;">暂无智能体配置，请点击"创建智能体"添加</div>
              <table v-else class="mcp-table">
                <thead><tr><th>图标</th><th>名称</th><th>描述</th><th>提示词</th><th>MCP服务</th><th>状态</th><th>操作</th></tr></thead>
                <tbody>
                  <tr v-for="profile in agentProfiles" :key="profile.id">
                    <td style="font-size:24px;text-align:center;">{{ profile.icon || '🤖' }}</td>
                    <td>
                      {{ profile.name }}
                      <span v-if="profile.is_default" class="mcp-status-badge mcp-status-active" style="margin-left:4px;font-size:11px;">默认</span>
                    </td>
                    <td style="max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{{ profile.description || '-' }}</td>
                    <td>
                      <span v-if="profile.prompts && profile.prompts.length > 0">{{ profile.prompts.map(p => p.name).join(', ') }}</span>
                      <span v-else style="color:#999;">{{ profile.prompt_name || '无' }}</span>
                    </td>
                    <td>
                      <span v-if="profile.mcp_servers && profile.mcp_servers.length > 0">{{ profile.mcp_servers.map(s => s.name).join(', ') }}</span>
                      <span v-else style="color:#999;">无</span>
                    </td>
                    <td>
                      <span class="mcp-status-badge" :class="profile.is_active ? 'mcp-status-active' : 'mcp-status-inactive'" @click="toggleAgentProfileActive(profile)" style="cursor:pointer;">
                        {{ profile.is_active ? '启用' : '停用' }}
                      </span>
                    </td>
                    <td>
                      <div class="mcp-action-group">
                        <button class="mcp-action-btn mcp-btn-edit" @click="openAgentEditForm(profile)">编辑</button>
                        <button v-if="!profile.is_default && profile.is_active" class="mcp-action-btn mcp-btn-test" @click="setDefaultAgentProfile(profile.id)">设为默认</button>
                        <button class="mcp-action-btn mcp-btn-delete" @click="deleteAgentProfile(profile.id)">删除</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-if="agentProfileModalMode === 'create' || agentProfileModalMode === 'edit'">
              <div style="margin-bottom:12px;">
                <button class="mcp-action-btn" @click="backToAgentList">← 返回列表</button>
              </div>
              <div class="mcp-form-group"><label>名称 *</label><input v-model="agentProfileForm.name" type="text" placeholder="智能体名称，如：数据分析助手" /></div>
              <div class="mcp-form-group">
                <label>图标</label>
                <div class="agent-icon-input-row">
                  <span class="agent-icon-preview">{{ agentProfileForm.icon || '🤖' }}</span>
                  <input v-model="agentProfileForm.icon" type="text" placeholder="输入 emoji 图标" class="agent-icon-input" />
                </div>
              </div>
              <div class="mcp-form-group"><label>描述</label><textarea v-model="agentProfileForm.description" rows="3" placeholder="描述该智能体的用途和能力"></textarea></div>
              <div class="mcp-form-group">
                <label>关联提示词</label>
                <div v-if="availablePrompts.length === 0" style="color:#999;font-size:13px;">暂无可用的系统提示词</div>
                <div v-else class="agent-mcp-checkboxes">
                  <label v-for="prompt in availablePrompts" :key="prompt.id" class="agent-mcp-checkbox-item">
                    <input type="checkbox" :value="prompt.id" v-model="agentProfileForm.prompt_ids" />
                    <span class="agent-mcp-checkbox-label"><strong>{{ prompt.name }}</strong></span>
                  </label>
                </div>
              </div>
              <div class="mcp-form-group">
                <label>默认提示词</label>
                <select v-model="agentProfileForm.prompt_id">
                  <option :value="null">-- 不设置默认提示词 --</option>
                  <option v-for="prompt in availablePrompts.filter(p => agentProfileForm.prompt_ids.includes(p.id))" :key="prompt.id" :value="prompt.id">{{ prompt.name }}</option>
                </select>
              </div>
              <div class="mcp-form-group">
                <label>关联 MCP 服务器</label>
                <div v-if="availableMcpServers.length === 0" style="color:#999;font-size:13px;">暂无可用的 MCP 服务器</div>
                <div v-else class="agent-mcp-checkboxes">
                  <label v-for="server in availableMcpServers" :key="server.id" class="agent-mcp-checkbox-item">
                    <input type="checkbox" :value="server.id" v-model="agentProfileForm.mcp_server_ids" />
                    <span class="agent-mcp-checkbox-label"><strong>{{ server.name }}</strong><span v-if="server.url" style="color:#999;font-size:12px;margin-left:6px;">{{ server.url }}</span></span>
                  </label>
                </div>
              </div>
              <div style="text-align:right;margin-top:16px;">
                <button class="mcp-action-btn" @click="backToAgentList" style="margin-right:8px;">取消</button>
                <button class="mcp-action-btn mcp-btn-primary" @click="saveAgentProfile">保存</button>
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>

    <!-- 统一弹出框 -->
    <Modal
      v-model:show="showModal"
      :title="modalTitle"
      :message="modalMessage"
      :details="modalDetails"
      :icon="modalIcon"
      :show-cancel="modalShowCancel"
      :confirm-text="modalConfirmText"
      :cancel-text="modalCancelText"
      @confirm="handleModalConfirm"
      @cancel="handleModalCancel"
    />

    <!-- 提示词管理模态框 -->
    <div v-if="showPromptModal" class="prompt-modal-overlay">
      <div class="prompt-modal-container" @click.stop>
        <div class="prompt-modal-header">
          <h2 class="prompt-modal-title">提示词管理</h2>
          <button class="prompt-modal-close" @click="closePromptEditor">×</button>
        </div>
        
        <!-- 标签切换（管理员显示系统提示词/用户提示词，普通用户显示系统/我的） -->
        <div class="prompt-tabs-nav">
          <button 
            class="prompt-tab-btn" 
            :class="{ active: promptModalTab === 'system' }"
            @click="promptModalTab = 'system'"
          >
            系统提示词
          </button>
          <button 
            v-if="authStore.userRole === 'admin'"
            class="prompt-tab-btn" 
            :class="{ active: promptModalTab === 'user' }"
            @click="promptModalTab = 'user'"
          >
            用户提示词
          </button>
          <button 
            v-if="authStore.userRole !== 'admin'"
            class="prompt-tab-btn" 
            :class="{ active: promptModalTab === 'my' }"
            @click="promptModalTab = 'my'"
          >
            我的提示词
          </button>
        </div>
        
        <div class="prompt-modal-body">
          <!-- 管理员：系统提示词标签 -->
          <div v-if="authStore.userRole === 'admin' && promptModalTab === 'system' && promptModalMode === 'view'" class="prompt-content">
            <div class="prompt-list-header">
              <button class="btn btn-primary" @click="createSystemPrompt">+ 创建系统提示词</button>
            </div>
            
            <div v-if="systemPrompts.length === 0" class="prompt-empty">暂无系统提示词</div>
            <draggable 
              v-else
              v-model="systemPrompts" 
              class="prompt-items"
              item-key="id"
              @end="onSystemPromptsOrderChange"
              handle=".drag-handle"
              animation="200"
            >
              <template #item="{element: prompt}">
                <div class="prompt-card">
                  <div class="prompt-card-header">
                    <div class="prompt-card-title">
                      <!-- 拖拽手柄 -->
                      <svg class="drag-handle" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="cursor: move;">
                        <line x1="9" y1="5" x2="9" y2="19"></line>
                        <line x1="15" y1="5" x2="15" y2="19"></line>
                      </svg>
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                        <polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline>
                        <line x1="12" y1="22.08" x2="12" y2="12"></line>
                      </svg>
                      <h4>{{ prompt.name }}</h4>
                      <span v-if="prompt.is_default" class="badge badge-default">默认</span>
                    </div>
                    <div class="prompt-card-actions">
                      <label class="toggle-switch">
                        <input 
                          type="checkbox" 
                          :checked="prompt.is_active" 
                          @change="toggleSystemPromptActive(prompt.id, !prompt.is_active)"
                        />
                        <span class="toggle-slider"></span>
                        <span class="toggle-label">{{ prompt.is_active ? '已启用' : '已禁用' }}</span>
                      </label>
                    </div>
                  </div>
                  <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                  <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                  <div class="prompt-card-footer">
                    <button class="btn btn-sm btn-primary" @click="editSystemPrompt(prompt)">编辑</button>
                    <button 
                      v-if="!prompt.is_default && prompt.is_active" 
                      class="btn btn-sm" 
                      @click="setDefaultSystemPrompt(prompt.id)"
                    >
                      设为默认
                    </button>
                    <button class="btn btn-sm btn-danger" @click="deleteSystemPrompt(prompt.id)">删除</button>
                  </div>
                </div>
              </template>
            </draggable>
          </div>
          
          <!-- 管理员：用户提示词标签（只读） -->
          <div v-if="authStore.userRole === 'admin' && promptModalTab === 'user' && promptModalMode === 'view'" class="prompt-content">
            <div v-if="allUserPrompts.length === 0" class="prompt-empty">暂无用户提示词</div>
            <div v-else class="prompt-items">
              <div v-for="prompt in allUserPrompts" :key="`user-${prompt.id}`" class="prompt-card readonly">
                <div class="prompt-card-header">
                  <div class="prompt-card-title">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                      <circle cx="12" cy="7" r="4"></circle>
                    </svg>
                    <h4>{{ prompt.name }}</h4>
                    <span class="badge badge-user">{{ prompt.full_name || prompt.username || '未知用户' }}</span>
                  </div>
                </div>
                <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                <div class="prompt-card-footer">
                  <button class="btn btn-sm btn-view" @click="viewUserPromptDetail(prompt)">查看详情</button>
                  <button class="btn btn-sm btn-primary" @click="convertUserPromptToSystem(prompt)">转为系统提示词</button>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 普通用户：系统提示词 + 我的提示词（通过标签切换） -->
          <div v-if="authStore.userRole !== 'admin'" class="prompt-content">
            <!-- 系统提示词（只读） -->
            <div v-if="promptModalMode === 'view' && promptModalTab === 'system'" class="prompt-section">
              <div v-if="systemPrompts.length === 0" class="prompt-empty">暂无系统提示词</div>
              <div v-else class="prompt-items">
                <div v-for="prompt in systemPrompts" :key="`sys-${prompt.id}`" class="prompt-card readonly">
                  <div class="prompt-card-header">
                    <div class="prompt-card-title">
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                      </svg>
                      <h4>{{ prompt.name }}</h4>
                      <span v-if="prompt.is_default" class="badge badge-default">默认</span>
                    </div>
                  </div>
                  <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                  <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                  <div class="prompt-card-footer">
                    <button class="btn btn-sm btn-view" @click="viewSystemPromptDetail(prompt)">查看详情</button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 我的个人提示词 -->
            <div v-if="promptModalMode === 'view' && promptModalTab === 'my'" class="prompt-section">
              <div class="section-header">
                <button class="btn btn-primary" @click="createMyPrompt">+ 创建个人提示词</button>
              </div>
              <div v-if="myPrompts.length === 0" class="prompt-empty">暂无个人提示词，点击"创建个人提示词"开始</div>
              <div v-else class="prompt-items">
                <div v-for="prompt in myPrompts" :key="`my-${prompt.id}`" class="prompt-card">
                  <div class="prompt-card-header">
                    <div class="prompt-card-title">
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                        <circle cx="12" cy="7" r="4"></circle>
                      </svg>
                      <h4>{{ prompt.name }}</h4>
                    </div>
                  </div>
                  <p v-if="prompt.description" class="prompt-card-desc">{{ prompt.description }}</p>
                  <div class="prompt-card-preview">{{ prompt.content.substring(0, 150) }}...</div>
                  <div class="prompt-card-footer">
                    <button class="btn btn-sm btn-primary" @click="editMyPrompt(prompt)">编辑</button>
                    <button class="btn btn-sm btn-danger" @click="deleteMyPrompt(prompt.id)">删除</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 创建/编辑系统提示词表单（管理员） -->
          <div v-if="authStore.userRole === 'admin' && promptModalTab === 'system' && (promptModalMode === 'create' || promptModalMode === 'edit')" class="prompt-editor">
            <div class="prompt-form-title">
              {{ promptModalMode === 'create' ? '创建系统提示词' : '编辑系统提示词' }}
            </div>
            <div class="prompt-form-group">
              <label>提示词名称 <span class="required">*</span></label>
              <input type="text" v-model="promptForm.name" placeholder="请输入提示词名称" />
            </div>
            <div class="prompt-form-group">
              <label>提示词描述</label>
              <input type="text" v-model="promptForm.description" placeholder="简要描述此提示词的用途（可选）" />
            </div>
            <div class="prompt-form-group">
              <label>提示词内容 <span class="required">*</span></label>
              <textarea 
                v-model="promptForm.content" 
                class="prompt-content-editor"
                placeholder="请输入提示词内容..."
                rows="6"
              ></textarea>
              <div class="prompt-char-count">{{ promptForm.content.length }} 字符</div>
            </div>
            <div class="prompt-form-group">
              <label class="checkbox-label">
                <input type="checkbox" v-model="promptForm.is_active" />
                <span>启用此提示词（用户可见并可选择）</span>
              </label>
            </div>
            <div class="prompt-form-actions">
              <button class="btn btn-secondary" @click="promptModalMode = 'view'">取消</button>
              <button class="btn btn-primary" @click="saveSystemPrompt">
                {{ promptModalMode === 'create' ? '创建' : '保存' }}
              </button>
            </div>
          </div>
          
          <!-- 系统提示词详情（覆盖式，只读，普通用户/管理员查看） -->
          <div v-if="promptModalMode === 'systemDetail' && viewedSystemPrompt" class="prompt-editor">
            <div class="prompt-form-title">
              {{ viewedSystemPrompt.user_id ? '用户提示词详情' : '系统提示词详情' }}
            </div>
            <div class="prompt-form-group" v-if="viewedSystemPrompt.user_id">
              <label>创建用户</label>
              <div class="prompt-detail-field">
                {{ viewedSystemPrompt.full_name || viewedSystemPrompt.username || '未知用户' }}
                <span class="badge badge-user" style="margin-left: 8px;">用户提示词</span>
              </div>
            </div>
            <div class="prompt-form-group">
              <label>提示词名称</label>
              <div class="prompt-detail-field">{{ viewedSystemPrompt.name }}</div>
            </div>
            <div class="prompt-form-group" v-if="viewedSystemPrompt.description">
              <label>提示词描述</label>
              <div class="prompt-detail-field">{{ viewedSystemPrompt.description }}</div>
            </div>
            <div class="prompt-form-group">
              <label>提示词内容</label>
              <div class="prompt-detail-content">
                {{ viewedSystemPrompt.content }}
              </div>
            </div>
            <div class="prompt-form-actions">
              <button class="btn btn-secondary" @click="closeSystemPromptDetail">关闭</button>
            </div>
          </div>
          
          <!-- 创建/编辑个人提示词表单 -->
          <div 
            v-if="authStore.userRole !== 'admin' && promptModalTab === 'my' && (promptModalMode === 'create' || promptModalMode === 'edit')" 
            class="prompt-editor"
          >
            <div class="prompt-form-title">
              {{ promptModalMode === 'create' ? '创建个人提示词' : '编辑个人提示词' }}
            </div>
            <div class="prompt-form-group">
              <label>提示词名称 <span class="required">*</span></label>
              <input type="text" v-model="promptForm.name" placeholder="请输入提示词名称" />
            </div>
            <div class="prompt-form-group">
              <label>提示词描述</label>
              <input type="text" v-model="promptForm.description" placeholder="简要描述此提示词的用途（可选）" />
            </div>
            <div class="prompt-form-group">
              <label>提示词内容 <span class="required">*</span></label>
              <textarea 
                v-model="promptForm.content" 
                class="prompt-content-editor"
                placeholder="请输入提示词内容..."
                rows="6"
              ></textarea>
              <div class="prompt-char-count">{{ promptForm.content.length }} 字符</div>
            </div>
            <div class="prompt-form-actions">
              <button class="btn btn-secondary" @click="promptModalMode = 'view'">取消</button>
              <button class="btn btn-primary" @click="saveMyPrompt">
                {{ promptModalMode === 'create' ? '创建' : '保存' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 限制提示模态框 -->
    <div v-if="showLimitModal" class="limit-modal-overlay">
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
          <button class="limit-btn" @click="closeLimitModal">知道了</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'
import { useUserManagementStore } from '../stores/userManagement'
import { usePromptManagement } from '../composables/usePromptManagement'
import { useMcpManagement } from '../composables/useMcpManagement'
import { useAgentProfileManagement } from '../composables/useAgentProfileManagement'
import Modal from '../components/Modal.vue'
import { TEXTS } from '../constants/texts'
import api from '../api/index.js'
import draggable from 'vuedraggable'

// 配置 marked
marked.setOptions({
  breaks: true, // 支持 GitHub 风格的换行
  gfm: true, // 启用 GitHub 风格的 Markdown
  tables: true, // 启用表格支持
  pedantic: false,
  sanitize: false,
  smartLists: true,
  smartypants: false
})

// 使用stores
const authStore = useAuthStore()
const chatStore = useChatStore()
const userManagementStore = useUserManagementStore()

// 使用路由
const router = useRouter()
const route = useRoute()
// 响应式数据
const isLoggedIn = ref(false)
const sidebarOpen = ref(false)
const username = ref('')
const password = ref('')
const messageInput = ref('')
const currentChatTitle = ref(TEXTS.app.defaultChatTitle)
const isGenerating = ref(false)
const currentAbortController = ref(null)
const currentAssistantContent = ref('')
// 待发送消息（用户直接打字但还没选智能体时暂存）
const pendingMessage = ref('')
// 节流定时器已移除
let userHasScrolled = ref(false)  // 用户是否主动滚动
let isNearBottom = ref(true)  // 是否在底部附近

// 记录最近一次发送的用户问题，用于中断时保存部分响应时避免丢失原始提问
const lastUserMessage = ref('')

// 限制提示模态框相关
const showLimitModal = ref(false)
const limitMessage = ref('')
const currentUsage = ref('')
const dailyLimit = ref('')

// 统一弹出框相关变量
const showModal = ref(false)
const modalTitle = ref('提示')
const modalMessage = ref('')
const modalDetails = ref(null)
const modalIcon = ref('')
const modalShowCancel = ref(false)
const modalConfirmText = ref('确定')
const modalCancelText = ref('取消')
const modalCallback = ref(null)

// 添加用户相关变量
const newUser = ref({
  username: '',
  password: '',
  full_name: '',
  role: 'user',
  daily_chat_limit: 50,
  is_active: true
})
const isAddingUser = ref(false)

// 标签页管理
const activeTab = ref('users')

// 系统设置弹窗
const showAdminSettingsModal = ref(false)
const settingsTab = ref('users') // 'users' | 'mcp' | 'agents'

// 搜索相关
const searchQuery = ref('')
const searchResults = ref([])

// 智能体选择下拉（右上角）
const showAgentDropdown = ref(false)
const agentDropdownRef = ref(null)

const toggleAgentDropdown = () => {
  showAgentDropdown.value = !showAgentDropdown.value
  // 打开时关闭提示词下拉
  if (showAgentDropdown.value) {
    closePromptDropdown()
  }
}

const selectAgentFromDropdown = async (profileId) => {
  showAgentDropdown.value = false
  // 立即设置选中的智能体信息到 header
  const profile = activeAgentProfiles.value.find(p => p.id === profileId)
  if (profile) {
    selectedAgent.value = { id: profile.id, name: profile.name, icon: profile.icon || '🤖' }
  }
  await createConversation(profileId)
  // 重新加载对话列表，让侧边栏也有 agent 信息
  await chatStore.loadConversations()
  // 如果有暂存消息，自动发送
  if (pendingMessage.value && chatStore.currentConversationId) {
    messageInput.value = pendingMessage.value
    pendingMessage.value = ''
    await sendMessage()
  }
}

// 当前会话的智能体信息
// 优先用手动设置的 selectedAgent（选完智能体立刻有），否则从 conversations 里读
const selectedAgent = ref(null)
const currentConversationAgent = computed(() => {
  if (selectedAgent.value) return selectedAgent.value
  if (!chatStore.currentConversationId) return null
  const conv = chatStore.conversations.find(c => c.id === chatStore.currentConversationId)
  if (conv && conv.agent_name) {
    return { id: conv.agent_profile_id, name: conv.agent_name, icon: conv.agent_icon || '🤖' }
  }
  return null
})

// 默认智能体（下拉按钮在没有对话时显示）
const defaultAgentProfile = computed(() => {
  return activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0] || null
})

// 提示词下拉过滤：按当前智能体的关联提示词过滤
const filteredSystemPrompts = computed(() => {
  const agent = currentConversationAgent.value
  if (agent && agent.id) {
    // 找到当前智能体的 prompts 列表
    const profile = activeAgentProfiles.value.find(p => p.id === agent.id)
    if (profile && profile.prompts && profile.prompts.length > 0) {
      const promptIds = new Set(profile.prompts.map(p => p.id))
      return systemPrompts.value.filter(p => promptIds.has(p.id))
    }
  }
  // 没有当前智能体或智能体没有关联提示词 → 显示所有系统提示词
  return systemPrompts.value
})

// 统一弹出框处理函数（需在 composable 初始化前定义）
const showAlert = (message, title = '提示', icon = '') => {
  modalTitle.value = title
  modalMessage.value = message
  modalIcon.value = icon
  modalShowCancel.value = false
  modalConfirmText.value = '确定'
  modalCallback.value = null
  showModal.value = true
}

const showConfirm = (message, title = '确认', icon = '❓') => {
  modalTitle.value = title
  modalMessage.value = message
  modalIcon.value = icon
  modalShowCancel.value = true
  modalConfirmText.value = '确定'
  modalCancelText.value = '取消'
  modalCallback.value = null
  showModal.value = true
  return new Promise((resolve) => {
    modalCallback.value = resolve
  })
}

// 提示词管理（提取到 composable）
const {
  showPromptDropdown,
  promptDropdownRef,
  handleClickOutside,
  togglePromptDropdown,
  closePromptDropdown,
  selectPrompt,
  showPromptModal,
  promptModalTab,
  promptModalMode,
  currentPrompt,
  promptForm,
  viewedSystemPrompt,
  systemPrompts,
  myPrompts,
  allUserPrompts,
  currentUserPromptId,
  currentPromptName,
  openPromptEditor,
  closePromptEditor,
  initPromptEditorFromRoute,
  loadAvailablePrompts,
  viewSystemPromptDetail,
  viewUserPromptDetail,
  closeSystemPromptDetail,
  loadSystemPrompts,
  loadAllUserPrompts,
  convertUserPromptToSystem,
  createSystemPrompt,
  editSystemPrompt,
  saveSystemPrompt,
  deleteSystemPrompt,
  setDefaultSystemPrompt,
  toggleSystemPromptActive,
  onSystemPromptsOrderChange,
  loadMyPrompts,
  createMyPrompt,
  editMyPrompt,
  saveMyPrompt,
  deleteMyPrompt,
  setCurrentPrompt
} = usePromptManagement({ showAlert, showConfirm })

const {
  showMcpModal,
  mcpModalMode,
  mcpServers,
  currentMcpServer,
  mcpForm,
  testStatus,
  testMessage,
  mcpTools,
  selectedTool,
  toolParams,
  toolResult,
  toolLoading,
  loadMcpServers,
  openMcpManagement,
  closeMcpModal,
  openCreateForm,
  openEditForm,
  saveMcpServer,
  deleteMcpServer,
  toggleMcpServerActive,
  openTestPanel,
  testConnection,
  loadTools,
  selectToolForTest,
  callTool,
  backToList,
} = useMcpManagement({ showAlert, showConfirm })

const {
  showAgentProfileModal,
  agentProfileModalMode,
  agentProfiles,
  activeAgentProfiles,
  currentAgentProfile,
  agentProfileForm,
  availablePrompts,
  availableMcpServers,
  loadAgentProfiles,
  loadActiveAgentProfiles,
  openAgentProfileManagement,
  closeAgentProfileModal,
  openCreateForm: openAgentCreateForm,
  openEditForm: openAgentEditForm,
  saveAgentProfile,
  deleteAgentProfile,
  toggleAgentProfileActive,
  setDefaultAgentProfile,
  backToList: backToAgentList,
  showAgentSelectModal,
  openAgentSelectForNewConversation,
  closeAgentSelectModal,
} = useAgentProfileManagement({ showAlert, showConfirm })

// 监听标签页切换
watch(activeTab, async (newTab) => {
  if (newTab === 'users' && userManagementStore.showModal) {
    // 切换到用户列表时重新加载数据
    await refreshUserList()
  }
})

// 登录函数
const login = async () => {
  if (!username.value || !password.value) {
    showAlert('请输入用户名和密码', '登录提示', '⚠️')
    return
  }
  
  const result = await authStore.login(username.value, password.value)
  if (result.success) {
    isLoggedIn.value = true
    await chatStore.loadConversations()
    await loadAvailablePrompts() // 加载可用提示词列表
    await loadActiveAgentProfiles() // 加载智能体列表
  } else {
    showAlert(result.error, '登录失败', '❌')
  }
}


// 组件方法
const createConversation = async (agentProfileId = null) => {
  // 清空当前标题和聊天消息
  currentChatTitle.value = '新对话'
  const chatMessages = document.querySelector('.chat-messages')
  if (chatMessages) {
    chatMessages.innerHTML = ''
  }
  // 创建新会话，传递智能体配置ID
  await chatStore.createConversation(agentProfileId)
}

const handleNewConversation = async () => {
  sidebarOpen.value = false
  await loadActiveAgentProfiles()
  if (activeAgentProfiles.value.length === 0) {
    showAlert('暂无可用智能体，请联系管理员在系统设置中配置智能体', '提示')
    return
  }
  // 有默认智能体或只有一个，直接用它创建
  const defaultProfile = activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0]
  selectedAgent.value = { id: defaultProfile.id, name: defaultProfile.name, icon: defaultProfile.icon || '🤖' }
  await createConversation(defaultProfile.id)
  await chatStore.loadConversations()
}

const selectAgentAndCreateConversation = async (profileId) => {
  closeAgentSelectModal()
  // 立即设置选中的智能体信息到 header
  const profile = activeAgentProfiles.value.find(p => p.id === profileId)
  if (profile) {
    selectedAgent.value = { id: profile.id, name: profile.name, icon: profile.icon || '🤖' }
  }
  await createConversation(profileId)
  await chatStore.loadConversations()
  // 如果有暂存消息（用户直接打字触发的智能体选择），自动发送
  if (pendingMessage.value && chatStore.currentConversationId) {
    messageInput.value = pendingMessage.value
    pendingMessage.value = ''
    await sendMessage()
  }
}

const cancelAgentSelect = () => {
  closeAgentSelectModal()
  pendingMessage.value = ''
}

const selectConversation = async (conversationId, title) => {
  sidebarOpen.value = false
  // 如果正在生成，阻止切换
  if (isGenerating.value) {
    showAlert(
      '当前会话正在生成回复中，无法切换到其他会话。\n\n请选择：\n• 等待当前回复生成完成\n• 点击"停止生成"按钮后再切换',
      '正在生成中',
      '⏳'
    )
    return
  }
  // 先更新当前会话ID和标题，再加载历史，确保反馈接口拿到正确的会话ID
  chatStore.currentConversationId = conversationId
  currentChatTitle.value = title
  selectedAgent.value = null // 切换对话时清除手动选择，由 computed 从 conversations 读取
  await chatStore.loadConversationHistory(conversationId)
}

/**
 * 搜索历史对话
 * 搜索范围：用户提问内容（包括追问）
 * 使用服务器端搜索API，在数据库中搜索user_message字段
 */
const searchConversations = async () => {
  if (!searchQuery.value.trim()) {
    searchResults.value = []
    return
  }
  
  try {
    // 调用服务器端搜索API
    const response = await api.post('/conversations/search', {
      query: searchQuery.value
    })
    
    searchResults.value = response.data.conversations || []
  } catch (error) {
    console.error('搜索失败:', error)
    searchResults.value = []
  }
}

/**
 * 选择搜索结果
 */
const selectSearchResult = async (result) => {
  sidebarOpen.value = false
  // 保存搜索关键词到 store 用于高亮
  chatStore.highlightKeyword = searchQuery.value
  
  // 不再自动清空搜索框，保留搜索词
  // 用户可以手动点击清除按钮
  
  // 选择对话并等待消息加载完成
  await selectConversation(result.id, result.title)
  
  // 等待DOM更新后滚动到匹配位置
  await nextTick()
  scrollToHighlightedMessage()
}

/**
 * 清除搜索
 */
const clearSearch = () => {
  // 清空搜索框和搜索结果
  searchQuery.value = ''
  searchResults.value = []
  
  // 清除高亮关键词
  chatStore.highlightKeyword = ''
  
  // 移除所有高亮样式
  const highlightedElements = document.querySelectorAll('.highlight-message')
  highlightedElements.forEach(el => {
    el.classList.remove('highlight-message')
    // 恢复原始文本（移除 mark 标签）
    const text = el.textContent
    el.innerHTML = text
  })
}

/**
 * 滚动到高亮的消息位置
 */
const scrollToHighlightedMessage = () => {
  if (!chatStore.highlightKeyword) return
  
  // 延迟执行，确保DOM已更新和渲染完成
  // 立即滚动，不延迟
  const highlightedElement = document.querySelector('.highlight-message')
  if (highlightedElement) {
    highlightedElement.scrollIntoView({ 
      behavior: 'smooth', 
      block: 'center' 
    })
  }
}

const deleteConversation = async (conversationId) => {
  const confirmed = await showConfirm('确定要删除这个会话吗？', '删除会话', '🗑️')
  if (!confirmed) {
    return
  }

  try {
    const response = await api.delete(`/conversations/${conversationId}`)

    showAlert(response.data?.message || '会话已删除', '删除成功', '✅')

    // 重新加载会话列表
    await chatStore.loadConversations()

    // 如果删除的是当前会话，清空聊天区域
    if (conversationId === chatStore.currentConversationId) {
      chatStore.currentConversationId = null
      currentChatTitle.value = ''
      // 清空聊天消息
      const chatMessages = document.querySelector('.chat-messages')
      if (chatMessages) {
        chatMessages.innerHTML = ''
      }

      // 如果有其他会话，切换到第一个
      if (chatStore.conversations.length > 0) {
        await selectConversation(chatStore.conversations[0].id, chatStore.conversations[0].title)
      }
    }
  } catch (error) {
    console.error('删除会话失败:', error)
    const msg = error.response?.data?.detail || '删除会话失败，请稍后重试'
    showAlert(msg, '删除失败', '❌')
  }
}

const sendMessage = async () => {
  if (!messageInput.value.trim()) return

  // 如果当前还没有会话，用默认智能体自动创建
  if (!chatStore.currentConversationId) {
    await loadActiveAgentProfiles()
    if (activeAgentProfiles.value.length === 0) {
      showAlert('暂无可用智能体，请联系管理员在系统设置中配置智能体', '提示')
      return
    }
    const defaultProfile = activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0]
    selectedAgent.value = { id: defaultProfile.id, name: defaultProfile.name, icon: defaultProfile.icon || '🤖' }
    await createConversation(defaultProfile.id)
    await chatStore.loadConversations()
    if (!chatStore.currentConversationId) {
      showAlert('创建会话失败，请稍后重试', '提示')
      return
    }
  }
  
  // 如果正在生成，阻止发送
  if (isGenerating.value) {
    return
  }
  
  // 创建新的AbortController
  currentAbortController.value = new AbortController()
  isGenerating.value = true
  
  // 重置当前助手内容
  currentAssistantContent.value = ''
  
  // 显示用户消息
  displayMessage(messageInput.value, 'user')
  const message = messageInput.value
  // 记录本轮用户问题，供中断保存使用
  lastUserMessage.value = message
  messageInput.value = ''
  
  try {
    // 检查是否是新会话的第一条消息，如果是则更新标题
    const chatOutput = document.getElementById('chatOutput')
    const isFirstMessage = chatOutput.querySelectorAll('.message').length <= 1
    
      const response = await fetch(`/chat/${chatStore.currentConversationId}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`
      },
      body: JSON.stringify({ message: message }),
      signal: currentAbortController.value.signal
    })
    
    if (response.status === 429) {
      try {
        const errorData = await response.json()
        const errorMessage = errorData.detail || '今日对话次数已达上限'
        
        // 解析错误信息中的使用情况，格式如："今日对话次数已达上限 (2/2)"
        const match = errorMessage.match(/\((\d+)\/(\d+)\)/)
        let usage = ''
        let limit = ''
        
        if (match) {
          usage = match[1]
          limit = match[2]
        }
        
        showLimitModalFunc('今日对话次数已达上限', usage, limit)
      } catch (e) {
        showLimitModalFunc('今日对话次数已达上限')
      }
    } else if (response.status === 401) {
      showAlert('登录已过期，请重新登录', '登录过期', '⚠️')
      logout()
    } else if (response.status === 500) {
      try {
        const errorData = await response.json()
        if (errorData.detail) {
          if (errorData.detail.includes('已达上限') || errorData.detail.includes('限制')) {
            // 如果是限制相关的错误，显示限制提示模态框
            showLimitModalFunc(errorData.detail)
          } else {
            showAlert('服务器错误: ' + errorData.detail, '服务器错误', '❌')
          }
        } else {
          showAlert('服务器内部错误，请稍后重试或联系管理员', '服务器错误', '❌')
        }
      } catch (e) {
        showAlert('服务器内部错误，请稍后重试或联系管理员', '服务器错误', '❌')
      }
    } else if (response.ok) {
      // 如果是第一条消息，更新会话标题为消息内容
      if (isFirstMessage) {
        const shortTitle = message.length > 30 ? message.substring(0, 30) + '...' : message
        currentChatTitle.value = shortTitle
        
        // 更新服务器上的会话标题
        try {
          await api.put(`/conversations/${chatStore.currentConversationId}`, {
            title: shortTitle
          })
          
          // 立即重新加载会话列表以更新标题
          chatStore.loadConversations()
        } catch (titleError) {
          console.error('更新会话标题失败:', titleError)
        }
      }
      
      // 使用 chat store 的 handleSSE 函数处理流式响应
      await chatStore.handleSSE(response)
    } else {
      // 对于429状态码，已经在上面处理了，这里处理其他错误
      if (response.status !== 429) {
        showAlert('发送消息失败，请稍后重试', '发送失败', '❌')
      }
    }
  } catch (error) {
    if (error.name === 'AbortError') {
      displayMessage('生成已停止', 'assistant')
    } else {
      console.error('发送消息失败:', error)
      showAlert('发送消息失败，请稍后重试', '发送失败', '❌')
    }
  } finally {
    // 恢复发送按钮状态
    isGenerating.value = false
    currentAbortController.value = null
  }
}

// 停止生成
const stopGeneration = async () => {
  // 设置中断标志
  isGenerating.value = false
  
  // 中断网络请求
  if (currentAbortController.value) {
    currentAbortController.value.abort()
    currentAbortController.value = null
  }
  
  // 调用后端中断API
  if (chatStore.currentConversationId) {
    try {
      await api.post(`/chat/${chatStore.currentConversationId}/stop`)
    } catch (error) {
      console.error('调用中断API出错:', error)
    }
  }
  
  // 保存已生成的部分内容到数据库
  const content = currentAssistantContent.value
  const hasContent = content && (
    typeof content === 'string' ? content.trim() : (Array.isArray(content) && content.length > 0)
  )
  if (chatStore.currentConversationId && hasContent) {
    savePartialResponse(chatStore.currentConversationId, content)
  }
}

// 保存部分响应到数据库
const savePartialResponse = async (conversationId, partialContent) => {
  try {
    let partialJson
    if (Array.isArray(partialContent)) {
      // AgentScope 格式（来自 agent_msg 的 convertAgentscopeMsgsToMessageArray 结果）
      partialJson = JSON.stringify(partialContent)
    } else {
      // 字符串格式（旧协议）
      let plainContent = String(partialContent || '')
      plainContent = plainContent.replace(/^\[部分响应 - 用户中断\]\s*/, '')
      plainContent = plainContent.replace(/<llm_text>/g, '').replace(/<\/llm_text>/g, '')
      partialJson = JSON.stringify([
        { role: 'assistant', content: plainContent, extra: {} }
      ])
    }
    
    try {
      await api.post(`/chat/${conversationId}`, {
        // user_message 始终保存原始用户问题，避免被"部分响应"提示覆盖
        message: lastUserMessage.value || '[部分响应 - 用户中断]',
        // assistant_message 保存为 JSON 数组字符串，格式与正常完整消息一致（仅内容为部分回答）
        partial_response: partialJson,
        is_partial: true
      })
      
      // 更新最后一条助手消息，添加中断标记
      const lastAssistantMessage = document.querySelector('.assistant-message:last-child')
      if (lastAssistantMessage) {
        lastAssistantMessage.innerHTML += '<div style="color: #dc3545; font-style: italic; margin-top: 10px; padding: 5px; border-left: 3px solid #dc3545; background: #f8f9fa;">[生成已停止 - 部分响应]</div>'
      }
    } catch (error) {
      console.error('保存部分响应失败:', error)
    }
  } catch (error) {
    console.error('保存部分响应出错:', error)
  }
}

// 显示消息 - 已移到 store 中，这里保留是为了组件内部使用
const displayMessage = chatStore.displayMessage

// 检测用户是否在底部附近（阈值50px）
const checkIfNearBottom = (container) => {
  if (!container) return true
  const threshold = 50
  const position = container.scrollTop + container.clientHeight
  const height = container.scrollHeight
  return height - position < threshold
}

// 平滑滚动到底部
const scrollToBottom = () => {
  const chatContainer = document.getElementById('chatOutput')
  if (chatContainer) {
    chatContainer.scrollTo({ top: chatContainer.scrollHeight, behavior: 'smooth' })
  }
}

// 实际更新DOM的函数
const updateAssistantMessage = (content) => {
  const chatContainer = document.getElementById('chatOutput')
  if (!chatContainer) return
  
  // 更新前检查是否在底部
  const wasNearBottom = checkIfNearBottom(chatContainer)
  
  let assistantDiv = document.querySelector('.assistant-message:last-child')
  
  if (!assistantDiv || assistantDiv.getAttribute('data-completed') === 'true') {
    assistantDiv = document.createElement('div')
    assistantDiv.className = 'message assistant-message'
    chatContainer.appendChild(assistantDiv)
  }
  
  const processedContent = processContent(content)
  
  // 只在内容真正变化时才更新
  if (assistantDiv.innerHTML !== processedContent) {
    // 实时保存所有 details 元素的打开状态（确保获取最新状态）
    const detailsElements = assistantDiv.querySelectorAll('details')
    const openStates = Array.from(detailsElements).map(detail => detail.open)
    
    // 更新内容
    assistantDiv.innerHTML = processedContent
    
    // 恢复 details 元素的打开状态
    const newDetailsElements = assistantDiv.querySelectorAll('details')
    newDetailsElements.forEach((detail, index) => {
      if (openStates[index]) {
        detail.open = true
      }
    })
    
    // 只有用户在底部附近时才自动滚动
    if (wasNearBottom && isNearBottom.value) {
      chatContainer.scrollTop = chatContainer.scrollHeight
    }
  }

const appendFeedbackButtons = (assistantDiv, messageId) => {
  if (!assistantDiv) return
  
  assistantDiv.setAttribute('data-message-id', messageId)
  
  if (assistantDiv.querySelector('.message-feedback')) return
  
  assistantDiv.insertAdjacentHTML('beforeend', getFeedbackButtonsHTML(messageId))
}

const getFeedbackButtonsHTML = (messageId) => {
  return `
    <div class="message-feedback">
      <button class="feedback-btn like-btn" data-message-id="${messageId}" data-type="1" title="点赞">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
          <path d="M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z"/>
        </svg>
      </button>
      <button class="feedback-btn dislike-btn" data-message-id="${messageId}" data-type="-1" title="点踩">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
          <path d="M15 3H6c-.83 0-1.54.5-1.84 1.22l-3.02 7.05c-.09.23-.14.47-.14.73v2c0 1.1.9 2 2 2h6.31l-.95 4.57-.03.32c0 .41.17.79.44 1.06L9.83 23l6.59-6.59c.36-.36.58-.86.58-1.41V5c0-1.1-.9-2-2-2zm4 0v12h4V3h-4z"/>
        </svg>
      </button>
    </div>
  `
}
}

// 处理内容，动态识别标签并进行美化
const processContent = (content) => {
  if (!content) return ''
  
  let processedContent = content
  let segments = []
  
  const llmTextRegex = /<llm_text>([\s\S]*?)<\/llm_text>/g
  const functionCallRegex = /function_call:\s*(\{[\s\S]*?\})/g
  const functionResultRegex = /function_result\s*\(([a-zA-Z0-9\-_\.]+)\):\s*([\s\S]*?)(?=\s*function_result|\s*function_call|$)/g
  
  let matches = []
  
  let llmMatch
  while ((llmMatch = llmTextRegex.exec(processedContent)) !== null) {
    matches.push({
      type: 'llm_text',
      start: llmMatch.index,
      end: llmMatch.index + llmMatch[0].length,
      content: llmMatch[0],
      data: llmMatch[1]
    })
  }
  
  let callMatch
  while ((callMatch = functionCallRegex.exec(processedContent)) !== null) {
    matches.push({
      type: 'function_call',
      start: callMatch.index,
      end: callMatch.index + callMatch[0].length,
      content: callMatch[0],
      data: callMatch[1]
    })
  }
  
  let resultMatch
  while ((resultMatch = functionResultRegex.exec(processedContent)) !== null) {
    const toolName = resultMatch[1]
    let resultContent = resultMatch[2].trim()
    
    resultContent = resultContent.replace(/^\s*/, '').replace(/\s*$/, '')
    
    if (resultContent) {
      matches.push({
        type: 'function_result',
        start: resultMatch.index,
        end: resultMatch.index + resultMatch[0].length,
        content: resultMatch[0],
        data: { toolName: toolName, result: resultContent }
      })
    }
  }
  
  matches.sort((a, b) => a.start - b.start)
  
  let lastIndex = 0
  for (const match of matches) {
    if (match.start > lastIndex) {
      const normalText = processedContent.substring(lastIndex, match.start)
      if (normalText.trim()) {
        segments.push({
          type: 'normal',
          content: normalText
        })
      }
    }
    
    segments.push({
      type: match.type,
      content: match.content,
      data: match.data
    })
    
    lastIndex = match.end
  }
  
  if (lastIndex < processedContent.length) {
    const normalText = processedContent.substring(lastIndex)
    if (normalText.trim()) {
      segments.push({
        type: 'normal',
        content: normalText
      })
    }
  }
  
  let result = ''
  
  for (const segment of segments) {
    switch (segment.type) {
      case 'llm_text':
        let llmText = segment.data
        
        llmText = llmText.replace(
          /```(\w+)?\n([\s\S]*?)```/g,
          (match, lang, code) => {
            const language = lang || 'text'
            return `<pre><code class="language-${language}">${code.trim()}</code></pre>`
          }
        )
        
        llmText = llmText.replace(
          /`([^`]+)`/g,
          '<code>$1</code>'
        )
        
        let llmMarkedResult = parseMarkdown(llmText)
        
        llmMarkedResult = llmMarkedResult.replace(
          /<table>/g,
          '<table style="border-collapse: collapse; border: 1px solid #ddd;">'  
        )
        llmMarkedResult = llmMarkedResult.replace(
          /<t[hd]\b/g,
          '<$& style="border: 1px solid #ddd; padding: 8px;"'
        )
        
        result += llmMarkedResult
        break
        
      case 'function_call':
        if (segment.data) {
          try {
              const parsed = JSON.parse(segment.data)
              const toolName = parsed.name || 'unknown'
              const toolArguments = parsed.arguments || {}
            
            result += `
              <details style="margin: 5px 0;">
                <summary style="cursor: pointer; color: #666; font-size: 12px;">🔧 ${toolName}</summary>
                <div style="padding: 8px; background: #f8f9fa; border-radius: 4px; margin: 5px 0; font-size: 11px;">
                  <strong>工具名称:</strong> ${toolName}<br>
                  <strong>参数:</strong>
                  <pre style="margin: 5px 0; font-size: 10px; overflow-x: auto;"><code>${JSON.stringify(toolArguments, null, 2)}</code></pre>
                </div>
              </details>
            `
          } catch (e) {
            result += `
              <details style="margin: 5px 0;">
                <summary style="cursor: pointer; color: #666; font-size: 12px;">🔧 工具调用</summary>
                <div style="padding: 8px; background: #f8f9fa; border-radius: 4px; margin: 5px 0; font-size: 11px;">
                  <pre style="margin: 5px 0; font-size: 10px; overflow-x: auto;"><code>${segment.data}</code></pre>
                </div>
              </details>
            `
          }
        }
        break
        
      case 'function_result':
        if (segment.data && segment.data.toolName && segment.data.result) {
          const toolName = segment.data.toolName
          const resultContent = segment.data.result.trim()
          
          result += `
            <details style="margin: 5px 0;">
              <summary style="cursor: pointer; color: #666; font-size: 12px;">📋 ${toolName}</summary>
              <div style="padding: 8px; background: #f8f9fa; border-radius: 4px; margin: 5px 0; font-size: 11px;">
                <strong>工具名称:</strong> ${toolName}<br>
                <strong>返回结果:</strong>
                <pre style="margin: 5px 0; font-size: 10px; overflow-x: auto; white-space: pre-wrap; word-wrap: break-word;"><code>${resultContent}</code></pre>
              </div>
            </details>
          `
        }
        break
        
      case 'normal':
        let normalText = segment.content
        
        normalText = normalText.replace(/^\s*}\s*$/, '')
        
        if (!normalText.trim()) break
        
        normalText = normalText.replace(
          /```(\w+)?\n([\s\S]*?)```/g,
          (match, lang, code) => {
            const language = lang || 'text'
            return `<pre><code class="language-${language}">${code.trim()}</code></pre>`
          }
        )
        
        normalText = normalText.replace(
          /`([^`]+)`/g,
          '<code>$1</code>'
        )
        
        let markedResult = parseMarkdown(normalText)
        
        markedResult = markedResult.replace(
          /<table>/g,
          '<table style="border-collapse: collapse; border: 1px solid #ddd;">'  
        )
        markedResult = markedResult.replace(
          /<t[hd]\b/g,
          '<$& style="border: 1px solid #ddd; padding: 8px;"'
        )
        
        result += markedResult
        break
    }
  }
  
  return result
}

// 使用 marked 库解析 Markdown
const parseMarkdown = (text) => {
  if (!text) return ''
  
  try {
    // 使用 marked 解析 Markdown，直接返回 HTML
    // 样式由 CSS 统一管理，不需要额外处理
    return marked.parse(text)
  } catch (error) {
    console.error('Markdown 解析错误:', error)
    // 如果解析失败，返回转义后的原始文本
    return escapeHtml(text).replace(/\n/g, '<br>')
  }
}

// HTML转义函数
const escapeHtml = (text) => {
  const div = document.createElement('div')
  div.textContent = text
  return div.innerHTML
}

const autoResize = (event) => {
  const textarea = event.target
  textarea.style.height = 'auto'
  textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px'
}

const handleKeyPress = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    if (isGenerating.value) return
    sendMessage()
  }
}

const logout = () => {
  authStore.logout()
  isLoggedIn.value = false
  username.value = ''
  password.value = ''
}

// ========== 系统设置弹窗 ==========
const openAdminSettings = async (tab = 'users') => {
  settingsTab.value = tab
  showAdminSettingsModal.value = true

  // 根据标签页加载对应数据
  if (tab === 'users') {
    activeTab.value = 'users'
    userManagementStore.openUserManagement()
    await refreshUserList()
  } else if (tab === 'mcp') {
    loadMcpServers()
  } else if (tab === 'agents') {
    loadAgentProfiles()
  }

  // 更新路由
  const routeMap = { users: 'AdminSettings', mcp: 'AdminSettingsMcp', agents: 'AdminSettingsAgents' }
  const targetRoute = routeMap[tab]
  if (router.currentRoute.value.name !== targetRoute) {
    router.push({ name: targetRoute })
  }
}

const switchSettingsTab = async (tab) => {
  settingsTab.value = tab
  if (tab === 'users') {
    activeTab.value = 'users'
    userManagementStore.openUserManagement()
    await refreshUserList()
  } else if (tab === 'mcp') {
    loadMcpServers()
  } else if (tab === 'agents') {
    loadAgentProfiles()
  }
}

const closeAdminSettings = () => {
  showAdminSettingsModal.value = false
  userManagementStore.closeUserManagement()
  // 返回主路由
  const settingsRoutes = ['AdminSettings', 'AdminSettingsMcp', 'AdminSettingsAgents']
  if (settingsRoutes.includes(router.currentRoute.value.name)) {
    router.push({ name: 'Chat' })
  }
}

// 更新用户限制
const updateUserLimit = async (userId) => {
  const input = document.getElementById(`daily_${userId}`)
  if (!input) return
  
  const newLimit = parseInt(input.value)
  if (isNaN(newLimit) || newLimit < 0) {
    showAlert('请输入有效的限制数值', '更新失败', '❌')
    return
  }
  
  try {
    await api.put(`/admin/users/${userId}/limits`, {
      daily_limit: newLimit
    })
    
    showAlert('用户限制更新成功', '更新成功', '✅')
    await loadUserUsage(userId)
  } catch (error) {
    console.error('更新用户限制失败:', error)
    const errorMessage = error.response?.data?.detail || '更新失败'
    showAlert(errorMessage, '更新失败', '❌')
  }
}

// 确认删除用户
const confirmDeleteUser = async (userId, username) => {
  if (userId === authStore.userId) {
    showAlert('不能删除自己的账户', '删除失败', '❌')
    return
  }
  
  if (!confirm(`确定要删除用户 "${username}" 吗？此操作不可恢复！`)) {
    return
  }
  
  const result = await userManagementStore.deleteUser(userId)
  if (result.success) {
    showAlert(result.message, '删除成功', '✅')
    await refreshUserList()
  } else {
    showAlert(result.message, '删除失败', '❌')
  }
}

// 加载用户使用情况
const loadUserUsage = async (userId) => {
  try {
    const response = await api.get(`/admin/users/${userId}/usage`)
    const data = response.data
    
    const usageSpan = document.getElementById(`usage_${userId}`)
    if (usageSpan) {
      const usage = data.usage
      usageSpan.textContent = `${usage.daily_count || 0}/${usage.daily_limit || 0}`
    }
  } catch (error) {
    console.error(`加载用户 ${userId} 使用情况失败:`, error)
  }
}

// 刷新用户列表显示
const refreshUserList = async () => {
  await userManagementStore.loadUserList()
  // 加载每个用户的使用情况
  if (userManagementStore.users && userManagementStore.users.length > 0) {
    await nextTick()
    // 为每个用户加载使用情况
    for (const user of userManagementStore.users) {
      loadUserUsage(user.id)
    }
  }
}

// 限制提示模态框方法
const showLimitModalFunc = (message, usage = '', limit = '') => {
  limitMessage.value = message
  currentUsage.value = usage
  dailyLimit.value = limit
  showLimitModal.value = true
}

const closeLimitModal = () => {
  showLimitModal.value = false
  limitMessage.value = ''
  currentUsage.value = ''
  dailyLimit.value = ''
}

const handleModalConfirm = () => {
  if (modalCallback.value) {
    modalCallback.value(true)
  }
}

const handleModalCancel = () => {
  if (modalCallback.value) {
    modalCallback.value(false)
  }
}

// 添加用户相关方法
const addUser = async () => {
  if (!newUser.value.username || !newUser.value.password || !newUser.value.full_name) {
    showAlert('请填写用户名、密码和姓名', '添加用户', '⚠️')
    return
  }
  
  isAddingUser.value = true
  
  try {
    const formData = new FormData()
    formData.append('username', newUser.value.username)
    formData.append('password', newUser.value.password)
    formData.append('full_name', newUser.value.full_name)
    formData.append('role', newUser.value.role)
    formData.append('daily_chat_limit', newUser.value.daily_chat_limit.toString())
    formData.append('is_active', newUser.value.is_active.toString())
    
    const response = await api.post('/admin/users', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    
    showAlert(`${response.data.message}，已切换到用户列表查看`, '添加成功', '✅')
    resetAddUserForm()
    // 切换到用户列表标签页并重新加载用户列表
    activeTab.value = 'users'
    await refreshUserList()
  } catch (error) {
    console.error('添加用户失败:', error)
    showAlert('添加用户失败，请稍后重试', '添加失败', '❌')
  } finally {
    isAddingUser.value = false
  }
}

const resetAddUserForm = () => {
  newUser.value = {
    username: '',
    password: '',
    full_name: '',
    role: 'user',
    daily_chat_limit: 50,
    is_active: true
  }
}


// 添加全局的saveUserLimits函数，供用户管理表格使用
window.saveUserLimits = async (userId) => {
  const dailyLimit = document.getElementById(`daily_${userId}`).value
  
  try {
    await api.put(`/admin/users/${userId}/limits`, {
      daily_limit: parseInt(dailyLimit)
    })
    
    showAlert('用户限制更新成功', '更新成功', '✅')
    // 重新加载使用统计
    userManagementStore.loadUserUsage(userId)
  } catch (error) {
    showAlert('更新失败: ' + error, '更新失败', '❌')
  }
}

// 添加全局的deleteUser函数，供用户管理表格使用
window.deleteUser = async (userId) => {
  const confirmed = await showConfirm(`确定要删除用户ID ${userId} 吗？`, '删除用户', '🗑️')
  if (!confirmed) {
    return
  }

  const result = await userManagementStore.deleteUser(userId)
  if (result.success) {
    showAlert(result.message, '删除成功', '✅')
    // 删除成功后刷新用户列表
    await refreshUserList()
  } else {
    showAlert(result.message, '删除失败', '❌')
  }
}

// 自动登出功能
const checkAuthStatus = () => {
  if (authStore.isLoggedIn && authStore.isTokenExpired()) {
    logout()
  }
}

// 定期检查认证状态
let authCheckInterval = null

// 事件监听器引用，用于清理
let feedbackClickHandler = null
let agentClickOutsideHandler = null

// 监听聊天区域滚动事件
const handleChatScroll = () => {
  const chatContainer = document.getElementById('chatOutput')
  if (!chatContainer) return

  const { scrollTop, clientHeight, scrollHeight } = chatContainer
  console.log('[scroll-debug]', { scrollTop, clientHeight, scrollHeight, gap: scrollHeight - scrollTop - clientHeight })

  // 检测用户是否在底部附近
  isNearBottom.value = checkIfNearBottom(chatContainer)
  console.log('[scroll-debug] isNearBottom =', isNearBottom.value)

  // 如果用户主动向上滚动（不在底部），标记为已滚动
  if (!isNearBottom.value) {
    userHasScrolled.value = true
  } else {
    // 如果回到底部，重置标记
    userHasScrolled.value = false
  }
}

// 反馈弹窗相关
const showFeedbackModal = ref(false)
const feedbackMessageId = ref(null)
const feedbackText = ref('')
const feedbackType = ref(1) // 1: 点赞, -1: 点踩

/**
 * 处理点赞按钮点击
 */
const handleLike = (messageId) => {
  feedbackMessageId.value = messageId
  feedbackText.value = ''
  feedbackType.value = 1
  showFeedbackModal.value = true
}

/**
 * 处理点踩按钮点击
 */
const handleDislike = (messageId) => {
  feedbackMessageId.value = messageId
  feedbackText.value = ''
  feedbackType.value = -1
  showFeedbackModal.value = true
}

/**
 * 提交反馈（统一处理点赞和点踩）
 */
const submitFeedback = async () => {
  if (!feedbackText.value.trim()) {
    const promptText = feedbackType.value === 1 ? '请填写反馈内容' : '请填写问题描述'
    showAlert(promptText, '提示', '⚠️')
    return
  }
  
  const result = await chatStore.submitFeedback(feedbackMessageId.value, feedbackType.value, feedbackText.value)
  if (result.success) {
    // 更新按钮状态
    updateFeedbackButtons(feedbackMessageId.value, feedbackType.value)
    showFeedbackModal.value = false
    feedbackText.value = ''
    feedbackMessageId.value = null
    showAlert('感谢您的反馈！', '反馈成功', '✅')
  } else {
    showAlert('提交反馈失败: ' + result.error, '反馈失败', '❌')
  }
}

/**
 * 取消反馈
 */
const cancelFeedback = () => {
  showFeedbackModal.value = false
  feedbackText.value = ''
  feedbackMessageId.value = null
}

// 已移除消息编辑功能（保留历史代码位点，避免重新引入）

/**
 * 更新反馈按钮状态
 */
const updateFeedbackButtons = (messageId, feedbackType) => {
  const assistantDiv = document.querySelector(`.assistant-message[data-message-id="${messageId}"]`)
  if (!assistantDiv) return
  
  const likeBtn = assistantDiv.querySelector('.like-btn')
  const dislikeBtn = assistantDiv.querySelector('.dislike-btn')
  
  if (feedbackType === 1) {
    likeBtn?.classList.add('active')
    dislikeBtn?.classList.remove('active')
  } else if (feedbackType === -1) {
    dislikeBtn?.classList.add('active')
    likeBtn?.classList.remove('active')
  }
}

// 页面加载时检查登录状态
onMounted(async () => {
  // 使用auth store的checkAuth方法，会自动处理token过期
  if (authStore.checkAuth()) {
    isLoggedIn.value = true
    chatStore.loadConversations()
    
    // 每5分钟检查一次认证状态
    authCheckInterval = setInterval(checkAuthStatus, 5 * 60 * 1000)
    
    // 先加载可用的提示词列表
    await loadAvailablePrompts()
    // 加载启用的智能体列表（用于欢迎页卡片）
    await loadActiveAgentProfiles()

    // 如果通过 /admin/settings 路由进入，自动打开系统设置弹窗
    const settingsRouteMap = {
      'AdminSettings': 'users',
      'AdminSettingsMcp': 'mcp',
      'AdminSettingsAgents': 'agents'
    }
    if (authStore.userRole === 'admin' && settingsRouteMap[route.name]) {
      await openAdminSettings(settingsRouteMap[route.name])
    }

    // 如果通过 /prompt-management 路由进入，则自动打开提示词管理弹窗
    if (route.name === 'PromptManagement') {
      await initPromptEditorFromRoute()
    }
  }

  // 监听路由变化
  watch(() => route.name, async (newName) => {
    if (newName === 'PromptManagement' && isLoggedIn.value) {
      // 确保提示词数据已加载
      if (systemPrompts.value.length === 0 || myPrompts.value.length === 0) {
        await loadAvailablePrompts()
      }
      await initPromptEditorFromRoute()
    }
    // 处理设置路由（仅用于直接 URL 访问或刷新时）
    const settingsRouteMap = {
      'AdminSettings': 'users',
      'AdminSettingsMcp': 'mcp',
      'AdminSettingsAgents': 'agents'
    }
    if (settingsRouteMap[newName] && isLoggedIn.value && authStore.userRole === 'admin' && !showAdminSettingsModal.value) {
      await openAdminSettings(settingsRouteMap[newName])
    }
  })
  
  // 添加点击外部关闭下拉菜单的事件监听器
  agentClickOutsideHandler = (event) => {
    if (agentDropdownRef.value && !agentDropdownRef.value.contains(event.target)) {
      showAgentDropdown.value = false
    }
  }
  document.addEventListener('click', handleClickOutside)
  document.addEventListener('click', agentClickOutsideHandler)

  // 监听来自 chatStore 的最新助手内容，用于中断时保存部分响应
  chatStore.setAssistantContentListener((content) => {
    currentAssistantContent.value = content || ''
  })
  
  // 定义反馈按钮点击事件处理函数（使用命名函数以便移除）
  feedbackClickHandler = (e) => {
    // 先检查是否点击了 .message-feedback 区域
    const feedbackContainer = e.target.closest('.message-feedback')
    if (!feedbackContainer) return

    // 查找点赞/点踩按钮：先尝试 closest，如果失败则从容器中查找
    let target = e.target.closest('.feedback-btn')
    
    // 如果 closest 找不到（可能是点击了 SVG 内部），从容器中查找所有按钮
    if (!target) {
      const buttons = feedbackContainer.querySelectorAll('.feedback-btn')
      // 检查点击的元素是否在某个按钮内
      for (const btn of buttons) {
        if (btn.contains(e.target)) {
          target = btn
          break
        }
      }
    }
    
    if (!target) return
    
    // 阻止事件冒泡
    e.stopPropagation()
    
    // 读取数据属性（使用 getAttribute 更可靠）
    const messageId = target.getAttribute('data-message-id')
    const feedbackType = target.getAttribute('data-type')
    
    if (!messageId || !feedbackType) {
      console.warn('反馈按钮数据缺失:', { messageId, feedbackType, target })
      return
    }
    
    const messageIdNum = parseInt(messageId)
    const feedbackTypeNum = parseInt(feedbackType)
    
    if (isNaN(messageIdNum) || isNaN(feedbackTypeNum)) {
      console.warn('反馈按钮数据格式错误:', { messageId, feedbackType })
      return
    }
    
    // 调用对应的处理函数
    if (feedbackTypeNum === 1) {
      handleLike(messageIdNum)
    } else if (feedbackTypeNum === -1) {
      handleDislike(messageIdNum)
    }
  }
  
  // 绑定事件监听器的函数
  const bindFeedbackEvents = () => {
    const chatContainer = document.getElementById('chatOutput')
    if (chatContainer && feedbackClickHandler) {
      // 先移除旧的监听器（如果存在）
      chatContainer.removeEventListener('click', feedbackClickHandler, true)
      // 添加新的监听器（使用捕获阶段确保能捕获到事件）
      chatContainer.addEventListener('click', feedbackClickHandler, true)
    }
  }
  
  // 添加滚动事件监听和反馈按钮点击事件监听
  nextTick(() => {
    const chatContainer = document.getElementById('chatOutput')
    if (chatContainer) {
      chatContainer.addEventListener('scroll', handleChatScroll)
      bindFeedbackEvents()
    }
  })
  
  // 监听 isLoggedIn 变化，确保登录后事件监听器被绑定
  watch(isLoggedIn, (newVal) => {
    if (newVal) {
      nextTick(() => {
        const chatContainer = document.getElementById('chatOutput')
        if (chatContainer) {
          chatContainer.addEventListener('scroll', handleChatScroll)
        }
        bindFeedbackEvents()
      })
    }
  })
})

// 页面卸载时清理定时器和事件监听
onUnmounted(() => {
  if (authCheckInterval) {
    clearInterval(authCheckInterval)
  }
  
  // 移除滚动事件监听和反馈按钮点击事件监听
  const chatContainer = document.getElementById('chatOutput')
  if (chatContainer) {
    chatContainer.removeEventListener('scroll', handleChatScroll)
    if (feedbackClickHandler) {
      chatContainer.removeEventListener('click', feedbackClickHandler, true)
      feedbackClickHandler = null
    }
  }
  
  // 移除点击外部关闭下拉菜单的事件监听器
  document.removeEventListener('click', handleClickOutside)
  if (agentClickOutsideHandler) {
    document.removeEventListener('click', agentClickOutsideHandler)
    agentClickOutsideHandler = null
  }
})
</script>

<style scoped>
/* 这里只保留 Chat.vue 独有的样式，全局样式已在 style.css 中定义 */

/* ========== 流式输出性能优化 ========== */

/* 减少内容更新时的闪烁 */
.assistant-message {
  will-change: contents;
}

/* 禁用流式输出时的过渡动画，避免闪烁 */
.assistant-message table,
.assistant-message pre,
.assistant-message details,
.assistant-message tr {
  transition: none !important;
}

/* 但是允许 loading spinner 的动画 */
.assistant-message .tool-loading-spinner {
  transition: none !important;
  animation: tool-spin 0.8s linear infinite !important;
  /* 确保动画即使在 DOM 更新时也能保持流畅 */
  animation-play-state: running !important;
}

/* 流式输出时禁用hover效果，避免闪烁 */
.assistant-message:not([data-completed="true"]) table tr:hover,
.assistant-message:not([data-completed="true"]) details summary:hover {
  background: inherit !important;
}

/* 流式输出完成后启用hover效果 */
.assistant-message[data-completed="true"] table tr {
  transition: background-color 0.15s ease;
}

.assistant-message[data-completed="true"] table tr:hover {
  background: #f1f5f9;
}

.assistant-message[data-completed="true"] details summary {
  transition: background-color 0.15s ease;
}

.assistant-message[data-completed="true"] details summary:hover {
  background: #f1f5f9;
}

/* 流式输出时减少鼠标交互响应，避免闪烁 */
.assistant-message:not([data-completed="true"]) table,
.assistant-message:not([data-completed="true"]) details {
  pointer-events: auto;
}

.assistant-message:not([data-completed="true"]) table tr {
  pointer-events: none;
}

/* ========== 聊天区域滚动优化 ========== */

.chat-messages {
  overflow-y: auto;
  /* 使用 GPU 加速滚动 */
  transform: translateZ(0);
  -webkit-overflow-scrolling: touch;
  /* 防止滚动时的抖动 */
  overscroll-behavior: contain;
}

/* 表格和预格式化块的样式优化 */
.assistant-message pre {
  margin: 10px 0;
  max-width: 100%;
  overflow-x: auto;
}

/* ========== 编辑按钮样式（用户消息左侧的灰色小按钮） ========== */

.message-actions {
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 预留类名（当前未使用编辑按钮，仅占位防止样式报错） */
.edit-btn {}

.edit-warning {
  color: #ff9800;
  font-size: 13px;
  margin-bottom: 12px;
  padding: 8px;
  background: #fff3e0;
  border-radius: 4px;
}

/* ========== 智能体选择模态框样式 ========== */

.agent-select-container {
  background: #fff;
  border-radius: 12px;
  width: 480px;
  max-width: 90vw;
  max-height: 80vh;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
}
.agent-select-body {
  max-height: 60vh;
  overflow-y: auto;
}
.agent-select-list {
  padding: 8px;
}
.agent-select-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
  border: 1px solid transparent;
}
.agent-select-item:hover {
  background: #f1f5f9;
  border-color: #e2e8f0;
}
.agent-select-icon {
  font-size: 24px;
  flex-shrink: 0;
}
.agent-select-info {
  flex: 1;
  min-width: 0;
}
.agent-select-name {
  font-weight: 600;
  font-size: 14px;
  color: #1e293b;
}
.agent-select-desc {
  font-size: 12px;
  color: #64748b;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.agent-select-arrow {
  flex-shrink: 0;
  color: #94a3b8;
}

.dropdown-backdrop-mobile {
  display: none;
}

/* ========== Tablet: 768px – 1023px ========== */
@media (max-width: 1023px) {
  .prompt-dropdown-menu {
    max-width: 320px;
  }

  .admin-settings-container {
    width: 90vw;
    max-width: none;
  }

  .admin-settings-tabs {
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    flex-wrap: nowrap;
    scrollbar-width: none;
  }

  .admin-settings-tabs::-webkit-scrollbar {
    display: none;
  }

  .form-row {
    flex-direction: column;
    gap: 0;
  }

  .chat-header-actions {
    gap: 6px;
  }
}

/* ========== Mobile: < 768px ========== */
@media (max-width: 767px) {
  .prompt-management-dropdown {
    position: static;
  }

  .prompt-dropdown-menu {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    top: auto;
    width: 100vw;
    max-width: none;
    min-width: unset;
    border-radius: 16px 16px 0 0;
    max-height: 70vh;
    overflow-y: auto;
    animation: bottomSheetSlideIn 0.3s ease-out;
    z-index: 10001;
    box-shadow: 0 -4px 24px rgba(0, 0, 0, 0.15);
  }

  @keyframes bottomSheetSlideIn {
    from { transform: translateY(100%); }
    to   { transform: translateY(0); }
  }

  .dropdown-backdrop-mobile {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.4);
    z-index: 10000;
  }

  .admin-settings-overlay {
    align-items: flex-end;
  }

  .admin-settings-container {
    width: 100vw;
    max-width: none;
    max-height: 95vh;
    border-radius: 16px 16px 0 0;
  }

  .prompt-editor-overlay .prompt-editor-container {
    width: 100vw;
    max-width: none;
    max-height: 95vh;
    border-radius: 16px 16px 0 0;
  }

  .chat-header-actions {
    gap: 4px;
  }

  .prompt-dropdown-btn {
    padding: 6px 8px;
    font-size: 13px;
    gap: 4px;
  }

  /* 手机端只显示 icon，隐藏文字、badge、箭头 */
  .prompt-dropdown-btn .prompt-current-name,
  .prompt-dropdown-btn .prompt-current-badge,
  .prompt-dropdown-btn .dropdown-arrow {
    display: none;
  }

  /* 隐藏 header 里的 agent badge 和标题 */
  .header-agent-badge {
    display: none;
  }

  .chat-header-left {
    flex: 0;
    min-width: 0;
  }

  .settings-btn {
    width: 36px;
    height: 36px;
    min-height: 36px;
    padding: 6px;
  }

  .conversation-item {
    padding: 10px 12px;
    min-height: 44px;
  }

  .user-table {
    display: block;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }

  .mcp-table {
    display: block;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
}
</style>
