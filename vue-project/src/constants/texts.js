import { reactive } from 'vue'
import api from '../api/index.js'

const DEFAULT_PLATFORM_NAME = 'WY-Agent'
const DEFAULT_MARK = '/wy-agent-mark.svg'

export const TEXTS = reactive({
  app: {
    title: DEFAULT_PLATFORM_NAME,
    loginTitle: {
      icon: DEFAULT_MARK,
      text: DEFAULT_PLATFORM_NAME
    },
    brand: DEFAULT_PLATFORM_NAME,
    welcomeTitle: `欢迎使用 ${DEFAULT_PLATFORM_NAME}`,
    welcomeSubtitle: '构建、管理并运行你的智能体工作流',
    defaultChatTitle: DEFAULT_PLATFORM_NAME,
    pageTitle: DEFAULT_PLATFORM_NAME,
    favicon: DEFAULT_MARK
  },
  marketplace: {
    title: '智能体广场',
    searchPlaceholder: '搜索智能体...',
    filterAll: '全部',
    filterOfficial: '系统',
    filterMine: '我的',
    createTitle: '创建智能体',
    createDesc: '配置专属角色、工具和工作流',
    emptyText: '没有找到匹配的智能体',
    startChat: '开始对话',
    enterChat: '进入对话',
    backToMarketplace: '智能体广场',
    viewMore: '查看更多智能体'
  }
})

export async function loadPlatformConfig() {
  try {
    const res = await api.get('/platform-config')
    const name = res.data.platform_name
    if (name) {
      TEXTS.app.title = name
      TEXTS.app.loginTitle.text = name
      TEXTS.app.brand = name
      TEXTS.app.welcomeTitle = `欢迎使用 ${name}`
      TEXTS.app.defaultChatTitle = name
      TEXTS.app.pageTitle = name
      document.title = name
    }
  } catch (e) {
    console.warn('Failed to load platform config; using defaults.', e.message)
  }
}
