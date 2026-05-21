import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useAuthStore } from './auth'
import api from '../api/index.js'  // 导入配置好的axios实例
import { marked } from 'marked'
import morphdom from 'morphdom'

// 配置 marked
marked.setOptions({
  breaks: true,
  gfm: true,
  tables: true,
  pedantic: false,
  sanitize: false,
  smartLists: true,
  smartypants: false
})

export const useChatStore = defineStore('chat', () => {
  const authStore = useAuthStore()
  
  const conversations = ref([])
  const currentConversationId = ref(null)
  const messages = ref([])
  const highlightKeyword = ref('') // 用于搜索高亮的关键词

  // 用于通知组件当前最新的助手内容（例如中断时保存部分响应）
  let assistantContentListener = null
  const setAssistantContentListener = (listener) => {
    assistantContentListener = typeof listener === 'function' ? listener : null
  }

  // 已移除节流机制，改为立即更新

  // 完全按照原始HTML的createConversation函数
  const createConversation = async (agentProfileId = null) => {
    try {
      const payload = { title: '新对话' }
      if (agentProfileId) {
        payload.agent_profile_id = agentProfileId
      }

      const response = await api.post('/conversations', payload, {
        headers: { 'Content-Type': 'application/json' }
      })

      if (response.status === 200) {
        const data = response.data
        currentConversationId.value = data.conversation_id
        loadConversations()
        clearChat()
        // 返回新创建的会话ID，让组件更新路由
        return data.conversation_id
      }
      return null
    } catch (error) {
      console.error('创建会话失败:', error)
      return null
    }
  }

  // 完全按照原始HTML的loadConversations函数
  const loadConversations = async () => {
    try {
      const response = await fetch('/conversations', {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        conversations.value = data.conversations || []
        
        // 不再自动选择第一个会话，让路由处理
        // 如果路由中没有会话ID，组件会处理（创建新会话或跳转到第一个）
      } else {
        console.error('加载会话失败，状态码:', response.status)
      }
    } catch (error) {
      console.error('加载会话失败:', error)
    }
  }

  // 完全按照原始HTML的selectConversation函数
  const selectConversation = async (conversationId, title) => {
    currentConversationId.value = conversationId
    await loadConversationHistory(conversationId)
  }

  // 完全按照原始HTML的loadConversationHistory函数
  const loadConversationHistory = async (conversationId) => {
    console.log('loadConversationHistory 被调用，会话ID:', conversationId)
    console.log('当前 highlightKeyword:', highlightKeyword.value)
    try {
      const response = await fetch(`/conversations/${conversationId}/history`, {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        console.log('获取到历史消息数量:', data.history.length)
        clearChat()

        // 显示历史消息
        for (const hist_msg of data.history) {
          if (hist_msg.user_message) {
            displayMessage(hist_msg.user_message, 'user', hist_msg.id)
          }
          if (hist_msg.assistant_message) {
            // 历史消息也添加反馈按钮，传入消息ID
            // 检查是否是AgentScope格式（包含id和content数组的消息对象）
            let assistantContent = hist_msg.assistant_message
            try {
              const parsed = typeof assistantContent === 'string' ? JSON.parse(assistantContent) : assistantContent
              if (Array.isArray(parsed) && parsed.length > 0) {
                // 检查是否是AgentScope格式（消息对象包含id、name、role、content数组等字段）
                const firstMsg = parsed[0]
                if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
                  // 是AgentScope格式，先转换为标准消息数组
                  assistantContent = convertAgentscopeMsgsToMessageArray(parsed)
                } else {
                  // 已经是标准格式，直接使用
                  assistantContent = parsed
                }
              }
            } catch (e) {
              // 解析失败，使用原始内容
            }
            displayAssistantContent(assistantContent, hist_msg.id)
            
            // 加载并恢复反馈状态
            if (hist_msg.id) {
              await loadAndRestoreFeedback(hist_msg.id)
            }
          }
        }
        console.log('所有历史消息已显示')
      }
    } catch (error) {
      console.error('加载会话历史失败:', error)
    }
  }
  
  /**
   * 加载并恢复消息的反馈状态
   * @param {number} messageId - 消息ID
   */
  const loadAndRestoreFeedback = async (messageId) => {
    try {
      const feedbackData = await getFeedback(messageId)
      if (feedbackData && feedbackData.has_feedback && feedbackData.feedback) {
        // 恢复按钮状态
        const assistantDiv = document.querySelector(`.assistant-message[data-message-id="${messageId}"]`)
        if (!assistantDiv) return
        
        const likeBtn = assistantDiv.querySelector('.like-btn')
        const dislikeBtn = assistantDiv.querySelector('.dislike-btn')
        
        const feedbackType = feedbackData.feedback.feedback_type
        if (feedbackType === 1) {
          likeBtn?.classList.add('active')
          dislikeBtn?.classList.remove('active')
        } else if (feedbackType === -1) {
          dislikeBtn?.classList.add('active')
          likeBtn?.classList.remove('active')
        }
      }
    } catch (error) {
      console.error(`加载消息 ${messageId} 的反馈状态失败:`, error)
    }
  }

  // 完全按照原始HTML的sendMessage函数
  const sendMessage = async (message) => {
    if (!currentConversationId.value) {
      return { error: '请先选择或创建一个会话' }
    }
    
    if (!message.trim()) return
    
    // 显示用户消息
    displayMessage(message, 'user')
    
    try {
      const response = await fetch(`/chat/${currentConversationId.value}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authStore.token}`
        },
        body: JSON.stringify({ message: message })
      })
      
      if (response.status === 429) {
        try {
          const errorData = await response.json()
          return { error: errorData.detail || '今日对话次数已达上限', status: 429 }
        } catch (e) {
          return { error: '今日对话次数已达上限', status: 429 }
        }
      } else if (response.status === 401) {
        authStore.logout()
        return { error: '登录已过期，请重新登录', status: 401 }
      } else if (response.status === 500) {
        try {
          const errorData = await response.json()
          if (errorData.detail) {
            return { error: errorData.detail, status: 500 }
          } else {
            return { error: '服务器内部错误，请稍后重试或联系管理员', status: 500 }
          }
        } catch (e) {
          return { error: '服务器内部错误，请稍后重试或联系管理员', status: 500 }
        }
      } else if (response.ok) {
        // 检查是否是流式响应
        const contentType = response.headers.get('content-type') || ''
        if (contentType.includes('text/event-stream') || response.body) {
        await handleSSE(response)
        } else {
          // 非流式响应，直接解析 JSON
          const data = await response.json()
          if (data.assistant_message) {
            displayAssistantContent(data.assistant_message)
          }
        }
      } else {
        return { error: '发送消息失败: ' + response.statusText + ' (状态码: ' + response.status + ')', status: response.status }
      }
    } catch (error) {
      return { error: '发送消息失败: ' + error }
    }
  }

  // 处理 SSE 流式响应（兼容旧协议 & 新的原始 JSON chunk 协议）
  const handleSSE = async (response) => {
    if (!response.body) {
      console.error('响应没有 body，无法处理流式数据')
      return
    }
    
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    
    // 累积消息数组（直接存储 JSON 对象，用于实时渲染）
    let accumulatedMessages = []
    let messageId = null
    
    // AgentScope 消息累积：按 id 存储当前回答中每条 Msg 的最新内容
    const agentscopeMsgMap = new Map() // Map<msgId, Msg>
    
    const readStream = () => {
      return reader.read().then(({ done, value }) => {
        if (done) {
          return
        }
        
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        
        for (const line of lines) {
          if (line.trim() && line.startsWith('data: ')) {
            try {
              const jsonStr = line.slice(6).trim()
              if (jsonStr === '[DONE]') continue
              const data = JSON.parse(jsonStr)
              
              // 新协议：data 为上游智能体服务的原始消息数组（chunk）
              if (Array.isArray(data)) {
                // 直接用原始 chunk 构建完整助手内容字符串，然后覆盖渲染
                const chunkContent = buildAssistantContentFromChunk(data)
                if (chunkContent) {
                  // 将最新内容视为本轮对话的当前快照
                  messageId = null
                  accumulatedMessages = data
                  displayAssistantContent(chunkContent)
                  // 通知监听者最新内容（用于前端中断时保存部分响应）
                  if (assistantContentListener) {
                    assistantContentListener(chunkContent)
                  }
                }
                continue
              }

              // 旧协议：data 是带 type 字段的对象
              // 1) Agent Server 流式：type = agent_msg
              if (data.type === 'agent_msg') {
                const msg = data.msg
                if (msg && typeof msg === 'object' && msg.id) {
                  agentscopeMsgMap.set(msg.id, msg)
                  const msgsArray = Array.from(agentscopeMsgMap.values())
                  const renderMessages = convertAgentscopeMsgsToMessageArray(msgsArray)
                  displayAssistantContent(renderMessages)
                  if (assistantContentListener) assistantContentListener(renderMessages)
                }
                continue
              }
              // 2) 旧协议流式：type = assistant_content
              if (data.type === 'assistant_content') {
                // AgentScope 原始格式：content 是 Msg 对象 {id, name, role, content: [...], last}
                if (data.content && typeof data.content === 'object' && data.content.id) {
                  const msgObj = data.content
                  const msgId = msgObj.id
                  
                  // 按 id 累积当前回答中的所有 Msg（同一个 id 每次覆盖最新）
                  agentscopeMsgMap.set(msgId, msgObj)
                  
                  // 将累积的 Msg 列表转换为“渲染用消息数组”（兼容原来的 processMessageArray）
                  const msgsArray = Array.from(agentscopeMsgMap.values())
                  const renderMessages = convertAgentscopeMsgsToMessageArray(msgsArray)
                  
                  // 使用现有的数组渲染逻辑（包含工具调用 + 结果 + 转圈）
                  displayAssistantContent(renderMessages)
                  
                  // 同步通知最新内容（这里传数组，调用方如果要保存中间态可以自己处理）
                  if (assistantContentListener) {
                    assistantContentListener(renderMessages)
                  }
                } else {
                  // 旧格式：content 是字符串
                  const content = data.content || ''
                  if (content) {
                    displayAssistantContent(content)
                    // 同步通知最新内容
                    if (assistantContentListener) {
                      assistantContentListener(content)
                    }
                  }
                }
                continue
              }

              // 2) 停止信号
              if (data.type === 'stopped') {
                // 收到停止信号，停止读取流
                console.log('收到停止信号，停止读取 SSE 流')
                
                // 如果有已累积的消息，显示最后的内容（如果有 message_id，添加反馈按钮）
                if (accumulatedMessages && accumulatedMessages.length > 0) {
                  const chunkContent = buildAssistantContentFromChunk(accumulatedMessages)
                  if (chunkContent) {
                    displayAssistantContent(chunkContent, data.message_id || null)
                  }
                }
                
                reader.cancel()
                return
              }
              
              if (data.type === 'done') {
                // 流结束，添加反馈按钮（如果有 message_id，则以最后内容为准）
                if (data.message_id) {
                  messageId = data.message_id
                  // 直接给最后的 assistant div 添加反馈按钮
                  const chatContainer = document.getElementById('chatOutput')
                  if (chatContainer) {
                    const assistantDiv = chatContainer.querySelector('.assistant-message:last-child')
                    if (assistantDiv && assistantDiv.getAttribute('data-completed') !== 'true') {
                      // 标记为完成
                      assistantDiv.setAttribute('data-completed', 'true')
                      assistantDiv.setAttribute('data-message-id', messageId)
                      
                      // 添加反馈按钮
                      const feedbackHtml = `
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
                      // 在现有内容后添加反馈按钮
                      assistantDiv.insertAdjacentHTML('beforeend', feedbackHtml)
                    }
                  }
                }
              } else if (data.type === 'error') {
                // 错误消息
                console.error('SSE错误:', data.message)
              } else if (data.role === 'assistant') {
                // 兼容旧的增量 assistant 协议（不再推荐使用）
                const content = data.content || ''
                const function_call = data.function_call
                
                if (function_call) {
                  const function_id = data.extra?.function_id
                  const func_name = function_call.name
                  
                  const existingIdx = accumulatedMessages.findIndex(msg => 
                    msg.role === 'assistant' && 
                    msg.function_call?.name === func_name &&
                    msg.extra?.function_id === function_id
                  )
                  
                  if (existingIdx !== -1) {
                    accumulatedMessages[existingIdx] = data
                  } else {
                    accumulatedMessages.push(data)
                  }
                } else if (content) {
                  let lastContentIdx = -1
                  if (accumulatedMessages.length > 0) {
                    const lastMsg = accumulatedMessages[accumulatedMessages.length - 1]
                    if (lastMsg.role === 'assistant' && 
                        lastMsg.content !== undefined && 
                        !lastMsg.function_call) {
                      lastContentIdx = accumulatedMessages.length - 1
                    }
                  }
                  
                  if (lastContentIdx !== -1) {
                    accumulatedMessages[lastContentIdx] = {
                      ...accumulatedMessages[lastContentIdx],
                      content: accumulatedMessages[lastContentIdx].content + content
                    }
                  } else {
                    accumulatedMessages.push(data)
                  }
                }
                
                displayAssistantContent(accumulatedMessages)
              } else if (data.role === 'function') {
                // 兼容旧的 function 结果协议
                const function_id = data.extra?.function_id
                const func_name = data.name
                
                const existingIdx = accumulatedMessages.findIndex(msg => 
                  msg.role === 'function' && 
                  msg.name === func_name &&
                  msg.extra?.function_id === function_id
                )
                
                if (existingIdx !== -1) {
                  accumulatedMessages[existingIdx] = data
                } else {
                  accumulatedMessages.push(data)
                }
                
                displayAssistantContent(accumulatedMessages)
              }
            } catch (e) {
              console.error('Failed to parse SSE data:', e)
            }
          }
        }
        
        return readStream()
      }).catch(error => {
        console.error('SSE读取错误:', error)
      })
    }
    
    return readStream().catch(error => {
      console.error('流读取失败:', error)
    }).finally(() => {
      try { reader.cancel() } catch (_) {}
    })
  }

  /**
   * 检查消息是否包含搜索关键词
   */
  const containsKeyword = (text) => {
    if (!highlightKeyword.value || !text) return false
    return text.toLowerCase().includes(highlightKeyword.value.toLowerCase())
  }

  /**
   * 高亮显示文本中的关键词
   */
  const highlightText = (text) => {
    if (!highlightKeyword.value || !text) return text
    
    // 转义正则表达式特殊字符
    const keyword = highlightKeyword.value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const regex = new RegExp(`(${keyword})`, 'gi')
    return text.replace(regex, '<mark class="search-highlight">$1</mark>')
  }

  // 完全按照原始HTML的displayMessage函数
  const displayMessage = (content, role, messageId = null) => {
    const chatOutput = document.getElementById('chatOutput')
    if (!chatOutput) return

    // 移除欢迎消息（如果存在）
    const welcomeMsg = chatOutput.querySelector('.welcome-message')
    if (welcomeMsg) {
      welcomeMsg.remove()
    }

    // 发送新消息前，先判断当前是否接近底部（用户是否在看最新消息）
    const threshold = 50
    const position = chatOutput.scrollTop + chatOutput.clientHeight
    const height = chatOutput.scrollHeight
    const wasNearBottom = height - position < threshold

    const messageDiv = document.createElement('div')
    messageDiv.className = `message ${role}-message`
    if (messageId) {
      messageDiv.setAttribute('data-message-id', messageId)
    }

    if (role === 'assistant') {
      // 助手消息使用原有渲染逻辑
      const processedContent = processContent(content)
      messageDiv.innerHTML = processedContent
    } else if (role === 'user') {
      // 用户消息：仅渲染内容，不提供编辑功能
      if (containsKeyword(content)) {
        console.log('添加高亮消息:', content, '关键词:', highlightKeyword.value)
        messageDiv.classList.add('highlight-message')
        messageDiv.innerHTML = highlightText(content)
      } else {
        messageDiv.textContent = content
      }
    } else {
      // 其他角色（如 system）保持原有简单渲染
      messageDiv.textContent = content
    }

    chatOutput.appendChild(messageDiv)
    // 只有在之前接近底部时才自动滚动，避免实时输出期间强制把用户拉回底部
    if (wasNearBottom) {
    chatOutput.scrollTop = chatOutput.scrollHeight
    }
  }

  // 执行实际的 DOM 更新
  const performUpdate = (updateData) => {
    const { assistantDiv, processedContent, chatContainer, wasNearBottom } = updateData

    // 使用 morphdom 做增量 DOM patch，保留 <details> 的 open 状态
    const wrapper = document.createElement(assistantDiv.tagName)
    for (const attr of assistantDiv.attributes) {
      wrapper.setAttribute(attr.name, attr.value)
    }
    wrapper.innerHTML = processedContent

    morphdom(assistantDiv, wrapper, {
      childrenOnly: true,
      onBeforeElUpdated(fromEl, toEl) {
        if (fromEl.tagName === 'DETAILS' && fromEl.hasAttribute('open')) {
          toEl.setAttribute('open', '')
        }
        return true
      }
    })

    // 只有在用户本来就在底部附近时才自动滚动
    if (wasNearBottom) {
      chatContainer.scrollTop = chatContainer.scrollHeight
    }
  }

  // 显示 Assistant 消息内容（支持字符串或 JSON 数组）
  const displayAssistantContent = (content, messageId = null) => {
    const chatContainer = document.getElementById('chatOutput')
    if (!chatContainer) {
      return
    }
    
    // 更新前先判断当前是否接近底部
    const threshold = 50
    const position = chatContainer.scrollTop + chatContainer.clientHeight
    const height = chatContainer.scrollHeight
    const wasNearBottom = height - position < threshold
    
    let assistantDiv = document.querySelector('.assistant-message:last-child')
    
    if (!assistantDiv || assistantDiv.getAttribute('data-completed') === 'true') {
      assistantDiv = document.createElement('div')
      assistantDiv.className = 'message assistant-message'
      chatContainer.appendChild(assistantDiv)
    }
    
    // 处理内容：支持字符串和 JSON 数组两种格式
    let processedContent = ''
    
    // 尝试解析为 JSON 数组（新格式）
    if (typeof content === 'string' && (content.trim().startsWith('[') || content.trim().startsWith('{'))) {
      try {
        const parsed = JSON.parse(content)
        if (Array.isArray(parsed)) {
          // 检查是否是AgentScope格式（消息对象包含id、name、role、content数组等字段）
          if (parsed.length > 0) {
            const firstMsg = parsed[0]
            if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
              // 是AgentScope格式，先转换为标准消息数组
              const converted = convertAgentscopeMsgsToMessageArray(parsed)
              processedContent = processMessageArray(converted)
            } else {
              // 已经是标准格式，直接使用
              processedContent = processMessageArray(parsed)
            }
          } else {
            processedContent = ''
          }
        } else {
          // 不是数组，按字符串处理
          processedContent = processContent(content)
        }
      } catch (e) {
        // JSON 解析失败，按字符串处理
        processedContent = processContent(content)
      }
    } else if (Array.isArray(content)) {
      // 直接是数组（从流式输出累积来的）
      // 检查是否是AgentScope格式
      if (content.length > 0) {
        const firstMsg = content[0]
        if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
          // 是AgentScope格式，先转换为标准消息数组
          const converted = convertAgentscopeMsgsToMessageArray(content)
          processedContent = processMessageArray(converted)
        } else {
          // 已经是标准格式，直接使用
          processedContent = processMessageArray(content)
        }
      } else {
        processedContent = ''
      }
    } else {
      // 字符串格式（旧格式）
      processedContent = processContent(content)
    }
    
    // 如果提供了 messageId，说明消息已完成，添加反馈按钮
    if (messageId) {
      assistantDiv.setAttribute('data-completed', 'true')
      assistantDiv.setAttribute('data-message-id', messageId)
      
      // 添加反馈按钮
      const feedbackHtml = `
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
      assistantDiv.innerHTML = processedContent + feedbackHtml
    } else {
      // 实时更新：立即更新，不再节流
      performUpdate({
        assistantDiv,
        processedContent,
        chatContainer,
        wasNearBottom
      })
    }

    // 已经在 performUpdate 中处理了 details 状态恢复
  }

  /**
   * 处理 JSON 消息数组（新格式）- 直接从 JSON 生成 HTML
   * @param {Array} messages - 消息数组
   * @returns {string} HTML 字符串
   */
  const processMessageArray = (messages) => {
    if (!Array.isArray(messages)) {
      return ''
    }
    
    let result = ''
    
    // 步骤1：基于 tool_call_id 统计每次调用是否已有结果
    // 结构：{ [tool_call_id]: { name, hasResult } }
    const toolCallStatus = {}
    
    for (const msg of messages) {
      // 工具调用：assistant + function_call
      if (msg.role === 'assistant' && msg.function_call && msg.function_call.name) {
        const callId = msg.tool_call_id || null
        const toolName = msg.function_call.name
        if (!callId) continue
        if (!toolCallStatus[callId]) {
          toolCallStatus[callId] = { name: toolName, hasResult: false }
        }
      }
      // 工具结果：function + name + tool_call_id
      else if (msg.role === 'function' && msg.name && msg.tool_call_id) {
        const callId = msg.tool_call_id
        if (!toolCallStatus[callId]) {
          toolCallStatus[callId] = { name: msg.name, hasResult: true }
        } else {
          toolCallStatus[callId].hasResult = true
        }
      }
    }
    
    for (const msg of messages) {
      const role = msg.role
      const content = msg.content || ''
      
      // 跳过纯思考消息（reasoning_content 但没有实际内容）
      if (msg.reasoning_content && !content && !msg.function_call) {
        continue
      }
      
      // 处理 assistant 消息（包括普通文本 + 工具调用）
      if (role === 'assistant') {
        // 普通文本内容 - 直接渲染，不折叠
        if (content) {
          // 使用 parseMarkdown 直接渲染 Markdown
          result += parseMarkdown(content)
        }
        
        // Function call - 折叠显示（只有当 name 存在时才显示），并根据是否已有结果决定是否转圈
        if (msg.function_call && msg.function_call.name) {
          const funcName = msg.function_call.name
          const funcArgs = msg.function_call.arguments || {}
          const callId = msg.tool_call_id || null
          
          // 基于 tool_call_id 判断是否已有结果（若无 id，则不显示转圈）
          let needLoading = false
          if (callId && toolCallStatus[callId]) {
            needLoading = !toolCallStatus[callId].hasResult
          }
          
          // 根据是否需要 loading 渲染不同的 HTML
          if (needLoading) {
            result += `
              <details class="tool-call-block">
                <summary class="tool-call-summary">
                  <span class="tool-icon tool-icon-call"></span>
                  <span class="tool-name">${escapeHtml(funcName)}</span>
                  <span class="tool-status-badge loading">调用中</span>
                  <span class="tool-loading-spinner"></span>
                </summary>
                <div class="tool-detail">
                  <div class="tool-detail-label">参数</div>
                  <pre class="tool-detail-code"><code>${escapeHtml(JSON.stringify(funcArgs, null, 2))}</code></pre>
                </div>
              </details>
            `
          } else {
            result += `
              <details class="tool-call-block">
                <summary class="tool-call-summary">
                  <span class="tool-icon tool-icon-call"></span>
                  <span class="tool-name">${escapeHtml(funcName)}</span>
                  <span class="tool-status-badge done">已完成</span>
                </summary>
                <div class="tool-detail">
                  <div class="tool-detail-label">参数</div>
                  <pre class="tool-detail-code"><code>${escapeHtml(JSON.stringify(funcArgs, null, 2))}</code></pre>
                </div>
              </details>
            `
          }
        }
      }
      // 处理 function 结果 - 折叠显示（只有当 name 存在时才显示）
      else if (role === 'function' && msg.name) {
        const toolName = msg.name

        // 工具结果有两种常见格式：
        // 1) 直接是 Markdown 文本
        // 2) JSON 字符串，内部有 markdown_result 字段
        let markdownText = content || ''
        if (typeof markdownText === 'string' && markdownText.trim().startsWith('{')) {
          try {
            const parsed = JSON.parse(markdownText)
            if (parsed && typeof parsed.markdown_result === 'string') {
              markdownText = parsed.markdown_result
            }
          } catch (e) {
            // 解析失败则按原始内容处理
          }
        }

        const renderedResult = parseMarkdown(markdownText)

        result += `
          <details class="tool-result-block">
            <summary class="tool-result-summary">
              <span class="tool-icon tool-icon-result"></span>
              <span class="tool-name">${escapeHtml(toolName)}</span>
              <span class="tool-status-badge result">返回结果</span>
            </summary>
            <div class="tool-detail">
              <div class="tool-result-content">${renderedResult}</div>
            </div>
          </details>
        `
      }
    }
    
    return result
  }

  // 处理内容：解析 function_call 和 function_result，渲染普通文本
  const processContent = (content) => {
    if (!content) return ''
    
    let processedContent = content
    let segments = []
    
    // 匹配 function_call 和 function_result
    // 注意：遇到 <llm_text> 标签就停止匹配，避免把 assistant 内容也折叠进去
    const functionCallRegex = /function_call:\s*(\{[\s\S]*?\n\})/g
    const functionResultRegex = /function_result\s*\(([a-zA-Z0-9\-_\.]+)\):\s*([\s\S]*?)(?=\n\n<llm_text>|\n\nfunction_result|\n\nfunction_call|$)/g
    
    let matches = []
    
    // 提取 function_call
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
    
    // 提取 function_result
    let resultMatch
    while ((resultMatch = functionResultRegex.exec(processedContent)) !== null) {
      const toolName = resultMatch[1]
      let resultContent = resultMatch[2].trim()
      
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
    
    // 分割内容
    let lastIndex = 0
    for (const match of matches) {
      if (match.start > lastIndex) {
        const normalText = processedContent.substring(lastIndex, match.start)
        if (normalText.trim()) {
          segments.push({
            type: 'llm_text',  // 普通文本当作 llm_text 处理
            content: normalText,
            data: normalText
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
    
    // 处理剩余文本
    if (lastIndex < processedContent.length) {
      const normalText = processedContent.substring(lastIndex)
      if (normalText.trim()) {
        segments.push({
          type: 'llm_text',  // 普通文本当作 llm_text 处理
          content: normalText,
          data: normalText
        })
      }
    }
    
    let result = ''
    
    // 统计工具调用和结果（用于 loading 判断）
    const toolCallCounts = {}
    const toolResultCounts = {}
    for (const seg of segments) {
      if (seg.type === 'function_call') {
        try {
          const parsed = JSON.parse(seg.data)
          const name = parsed.name
          if (name) {
            toolCallCounts[name] = (toolCallCounts[name] || 0) + 1
          }
        } catch (e) {}
      } else if (seg.type === 'function_result' && seg.data && seg.data.toolName) {
        const name = seg.data.toolName
        toolResultCounts[name] = (toolResultCounts[name] || 0) + 1
      }
    }
    
    // 渲染时维护计数器
    const currentCallCounts = {}
    
    for (const segment of segments) {
      switch (segment.type) {
        case 'llm_text':
          // 直接使用 parseMarkdown，预处理已在内部统一完成
          result += parseMarkdown(segment.data)
          break
          
        case 'function_call':
          if (segment.data) {
            try {
              const parsed = JSON.parse(segment.data)
              const toolName = parsed.name
              const toolArguments = parsed.arguments || {}

              // 如果没有有效的工具名称，直接跳过，避免出现 "unknown" 折叠框
              if (!toolName) {
                break
              }
              
              // 更新计数器
              currentCallCounts[toolName] = (currentCallCounts[toolName] || 0) + 1
              
              // 判断是否需要 loading
              const callCount = currentCallCounts[toolName]
              const resultCount = toolResultCounts[toolName] || 0
              const needLoading = callCount > resultCount
              
              if (needLoading) {
                result += `
                  <details class="tool-call-block">
                    <summary class="tool-call-summary">
                      <span class="tool-icon tool-icon-call"></span>
                      <span class="tool-name">${escapeHtml(toolName)}</span>
                      <span class="tool-status-badge loading">调用中</span>
                      <span class="tool-loading-spinner"></span>
                    </summary>
                    <div class="tool-detail">
                      <div class="tool-detail-label">参数</div>
                      <pre class="tool-detail-code"><code>${escapeHtml(JSON.stringify(toolArguments, null, 2))}</code></pre>
                    </div>
                  </details>
                `
              } else {
                result += `
                  <details class="tool-call-block">
                    <summary class="tool-call-summary">
                      <span class="tool-icon tool-icon-call"></span>
                      <span class="tool-name">${escapeHtml(toolName)}</span>
                      <span class="tool-status-badge done">已完成</span>
                    </summary>
                    <div class="tool-detail">
                      <div class="tool-detail-label">参数</div>
                      <pre class="tool-detail-code"><code>${escapeHtml(JSON.stringify(toolArguments, null, 2))}</code></pre>
                    </div>
                  </details>
                `
              }
            } catch (e) {
              result += `
                <details class="tool-call-block">
                  <summary class="tool-call-summary">
                    <span class="tool-icon tool-icon-call"></span>
                    <span class="tool-name">工具调用</span>
                  </summary>
                  <div class="tool-detail">
                    <pre class="tool-detail-code"><code>${escapeHtml(String(segment.data))}</code></pre>
                  </div>
                </details>
              `
            }
          }
          break
          
        case 'function_result':
          if (segment.data && segment.data.toolName && segment.data.result) {
            const toolName = segment.data.toolName
            let resultContent = segment.data.result.trim()
            
            // 同样支持 JSON 包裹的 markdown_result
            if (resultContent && resultContent.trim().startsWith('{')) {
              try {
                const parsed = JSON.parse(resultContent)
                if (parsed && typeof parsed.markdown_result === 'string') {
                  resultContent = parsed.markdown_result
                }
              } catch (e) {
                // 解析失败则按原始内容处理
              }
            }
            
            const renderedResult = parseMarkdown(resultContent)

            result += `
              <details class="tool-result-block">
                <summary class="tool-result-summary">
                  <span class="tool-icon tool-icon-result"></span>
                  <span class="tool-name">${toolName}</span>
                  <span class="tool-status-badge result">返回结果</span>
                </summary>
                <div class="tool-detail">
                  <div class="tool-result-content">${renderedResult}</div>
                </div>
              </details>
            `
          }
          break
          
        case 'normal':
          let normalText = segment.content
          
          // 移除多余的花括号
          normalText = normalText.replace(/^\s*}\s*$/, '')
          
          if (!normalText.trim()) break
          
          // 直接使用 parseMarkdown，预处理已在内部统一完成
          result += parseMarkdown(normalText)
          break
      }
    }
    
    // 兜底清理：如果有单独一行多出来的 `}`，通常是解析 function_call 边界残留，直接移除
    result = result
      .replace(/<p>\s*}\s*<\/p>/g, '')
      .replace(/}\s*$/g, '')
    
    return result
  }

  // 使用 marked 库解析 Markdown
  const parseMarkdown = (text) => {
    if (!text) return ''
    
    // 统一预处理代码块和行内代码（确保所有路径渲染一致）
    let processedText = text
    
    // 1. 预处理代码块
    processedText = processedText.replace(
      /```(\w+)?\n([\s\S]*?)```/g,
      (match, lang, code) => {
        const language = lang || 'text'
        return `<pre><code class="language-${language}">${code.trim()}</code></pre>`
      }
    )
    
    // 2. 预处理行内代码
    processedText = processedText.replace(
      /`([^`]+)`/g,
      '<code>$1</code>'
    )
    
    try {
      // 使用 marked 解析 Markdown，直接返回 HTML
      return marked.parse(processedText)
    } catch (error) {
      console.error('Markdown 解析错误:', error)
      // 如果解析失败，返回转义后的原始文本
      return escapeHtml(processedText).replace(/\n/g, '<br>')
    }
  }

  // 完全按照原始HTML的escapeHtml函数
  const escapeHtml = (text) => {
    const div = document.createElement('div')
    div.textContent = text
    return div.innerHTML
  }

  // 完全按照原始HTML的clearChat函数
  const clearChat = () => {
    const chatOutput = document.getElementById('chatOutput')
    if (chatOutput) {
      chatOutput.innerHTML = ''
    }
  }

  /**
   * 提交消息反馈（点赞/点踩）
   * @param {number} messageId - 消息ID
   * @param {number} feedbackType - 反馈类型（1=点赞, -1=点踩）
   * @param {string|null} feedbackText - 点踩时的问题描述
   */
  const submitFeedback = async (messageId, feedbackType, feedbackText = null) => {
    try {
      const convId = Number(currentConversationId.value)
      const msgId = Number(messageId)
      if (!Number.isFinite(convId) || convId <= 0 || !Number.isFinite(msgId) || msgId <= 0) {
        return { success: false, error: '无效的会话ID或消息ID' }
      }
      const response = await api.post(
        `/conversations/${convId}/messages/${msgId}/feedback`,
        {
          feedback_type: feedbackType,
          feedback_text: feedbackText
        }
      )
      
      if (response.status === 200) {
        return { success: true, data: response.data }
      }
    } catch (error) {
      console.error('提交反馈失败:', error)
      return { success: false, error: error.message }
    }
  }

  /**
   * 获取消息的反馈状态
   * @param {number} messageId - 消息ID
   */
  const getFeedback = async (messageId) => {
    try {
      const convId = Number(currentConversationId.value)
      const msgId = Number(messageId)
      if (!Number.isFinite(convId) || convId <= 0 || !Number.isFinite(msgId) || msgId <= 0) {
        return null
      }
      const response = await api.get(
        `/conversations/${convId}/messages/${msgId}/feedback`
      )
      
      if (response.status === 200) {
        return response.data
      }
    } catch (error) {
      console.error('获取反馈失败:', error)
      return null
    }
  }

  /**
   * 将 AgentScope 的 Msg 列表转换为“渲染用消息数组”，
   * 结构兼容原来的 processMessageArray / displayAssistantContent。
   *
   * - 文本块（text）→ { role: 'assistant'|'system', content: '...' }
   * - 工具调用（tool_use）→ { role: 'assistant', function_call: { name, arguments }, tool_call_id }
   * - 工具结果（tool_result）→ { role: 'function', name, content, tool_call_id }
   *
   * @param {Array<Object>} msgs - AgentScope 的 Msg 对象数组
   * @returns {Array<Object>} 渲染用消息数组
   */
  const convertAgentscopeMsgsToMessageArray = (msgs) => {
    if (!Array.isArray(msgs)) return []
    
    const messages = []
    
    for (const msg of msgs) {
      if (!msg || typeof msg !== 'object') continue
      
      const role = msg.role || 'assistant'
      const contentBlocks = Array.isArray(msg.content) ? msg.content : []
      
      let textBuffer = ''
      
      for (const block of contentBlocks) {
        if (!block || typeof block !== 'object') continue
        
        const blockType = block.type
        
        if (blockType === 'text') {
          const text = block.text || ''
          if (text) {
            textBuffer += textBuffer ? '\n' + text : text
          }
        } else if (blockType === 'tool_use') {
          // 先把前面累积的文本刷出去
          if (textBuffer.trim()) {
            messages.push({
              role,
              content: textBuffer
            })
            textBuffer = ''
          }
          
          const toolName = block.name || ''
          const toolInput = block.input || {}
          const callId = block.id || null
          
          messages.push({
            role: 'assistant',
            function_call: {
              name: toolName,
              arguments: toolInput
            },
            tool_call_id: callId
          })
        } else if (blockType === 'tool_result') {
          // 先把前面累积的文本刷出去
          if (textBuffer.trim()) {
            messages.push({
              role,
              content: textBuffer
            })
            textBuffer = ''
          }
          
          const toolName = block.name || ''
          const callId = block.id || null
          let output = block.output
          
          // 规整 output 为字符串（可能是 ContentBlock 数组或对象）
          if (Array.isArray(output)) {
            const textParts = []
            for (const item of output) {
              if (item && typeof item === 'object' && item.type === 'text') {
                textParts.push(item.text || '')
              } else if (typeof item === 'string') {
                textParts.push(item)
              }
            }
            output = textParts.join('\n')
          } else if (typeof output === 'object' && output !== null) {
            output = JSON.stringify(output, null, 2)
          } else if (output == null) {
            output = ''
          } else {
            output = String(output)
          }
          
          messages.push({
            role: 'function',
            name: toolName,
            content: output,
            tool_call_id: callId
          })
        }
      }
      
      // 刷新剩余文本
      if (textBuffer.trim()) {
        messages.push({
          role,
          content: textBuffer
        })
      }
    }
    
    return messages
  }

  /**
   * 将内容（字符串、JSON字符串、消息数组）处理为渲染 HTML
   * 用于 ChatLayout 的 displayMessages 驱动渲染
   *
   * @param {string|Array} content - 消息内容
   * @returns {string} 渲染后的 HTML 字符串
   */
  const processAndRenderContent = (content) => {
    if (!content) return ''

    // 字符串格式：可能是纯文本、JSON字符串
    if (typeof content === 'string') {
      if (content.trim().startsWith('[') || content.trim().startsWith('{')) {
        try {
          const parsed = JSON.parse(content)
          if (Array.isArray(parsed)) {
            if (parsed.length > 0) {
              const firstMsg = parsed[0]
              if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
                const converted = convertAgentscopeMsgsToMessageArray(parsed)
                return processMessageArray(converted)
              }
              return processMessageArray(parsed)
            }
            return ''
          }
          return processContent(content)
        } catch (e) {
          return processContent(content)
        }
      }
      return processContent(content)
    }

    // 数组格式：直接处理
    if (Array.isArray(content)) {
      if (content.length > 0) {
        const firstMsg = content[0]
        if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
          const converted = convertAgentscopeMsgsToMessageArray(content)
          return processMessageArray(converted)
        }
        return processMessageArray(content)
      }
      return ''
    }

    return String(content)
  }

  /**
   * 根据上游智能体服务返回的原始消息数组构建助手内容字符串
   * 
   * @param {Array<Record<string, any>>} responseChunk - 智能体服务的一批消息（chunk）
   * @returns {string} 构建后的内容字符串（包含 <llm_text> / function_call / function_result 片段）
   */
  const buildAssistantContentFromChunk = (responseChunk) => {
    if (!Array.isArray(responseChunk) || responseChunk.length === 0) {
      return ''
    }

    let accumulatedContent = ''

    for (const msg of responseChunk) {
      if (!msg || typeof msg !== 'object') continue

      const role = msg.role
      const content = msg.content || ''
      const name = msg.name

      if (role === 'assistant') {
        // 累积助手文本内容，并用 <llm_text> 包裹，保持与后端历史记录展示逻辑一致
        if (accumulatedContent) {
          accumulatedContent += '\n\n'
        }
        accumulatedContent += `<llm_text>${content}</llm_text>`

        // 如果存在工具调用（function_call），以可解析的文本形式附加
        const functionCall = msg.function_call || {}
        if (functionCall && typeof functionCall === 'object') {
          const functionName = functionCall.name || ''
          const functionArgs = functionCall.arguments ?? {}
          const argsText = typeof functionArgs === 'string'
            ? functionArgs
            : JSON.stringify(functionArgs, null, 2)

          accumulatedContent += `\n\nfunction_call: {\n  "name": "${functionName}",\n  "arguments": ${argsText}\n}`
        }
      } else if (role === 'function') {
        // 工具调用结果，以 function_result (...) 形式附加
        const toolName = name || ''
        const toolContent = content || ''
        accumulatedContent += `\n\nfunction_result (${toolName}): ${toolContent}`
      }
    }

    return accumulatedContent
  }

  return {
    conversations,
    currentConversationId,
    messages,
    highlightKeyword,
    createConversation,
    loadConversations,
    selectConversation,
    loadConversationHistory,
    sendMessage,
    handleSSE,
    displayMessage,
    displayAssistantContent,
    processContent,
    processAndRenderContent,
    parseMarkdown,
    escapeHtml,
    clearChat,
    submitFeedback,
    getFeedback,
    buildAssistantContentFromChunk,
    convertAgentscopeMsgsToMessageArray,
    setAssistantContentListener
  }
})
