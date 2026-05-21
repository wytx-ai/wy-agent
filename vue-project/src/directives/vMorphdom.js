import morphdom from 'morphdom'

/**
 * v-morphdom 指令：替代 v-html，使用 morphdom 做增量 DOM patch。
 * 保留 <details> 的 open 状态，避免流式更新时用户交互被覆盖。
 *
 * 用法：<div v-morphdom="htmlString"></div>
 */
export const vMorphdom = {
  mounted(el, binding) {
    el.innerHTML = binding.value || ''
  },

  updated(el, binding) {
    if (binding.value === binding.oldValue) return

    // 构造一个同类型的虚拟容器，填入新 HTML
    const newEl = document.createElement(el.tagName)
    // 复制所有 attribute（class, id 等），确保 morphdom 不会误判根节点变化
    for (const attr of el.attributes) {
      newEl.setAttribute(attr.name, attr.value)
    }
    newEl.innerHTML = binding.value || ''

    morphdom(el, newEl, {
      // 不替换根节点本身（我们只 patch 子树）
      childrenOnly: true,

      onBeforeElUpdated(fromEl, toEl) {
        // 保留 <details> 的 open 状态
        if (fromEl.tagName === 'DETAILS' && fromEl.hasAttribute('open')) {
          toEl.setAttribute('open', '')
        }
        // 返回 true 表示允许 morphdom 继续更新此节点
        return true
      }
    })
  }
}

export default vMorphdom
