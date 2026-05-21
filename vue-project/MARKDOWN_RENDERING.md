# Markdown 流式渲染方案

## 使用的技术

### marked.js
- **成熟的 Markdown 解析库**，被广泛使用（GitHub、npm 等）
- 支持 GitHub Flavored Markdown (GFM)
- 自动处理表格、代码块、列表等复杂格式
- 性能优化，适合流式渲染

## 配置说明

```javascript
marked.setOptions({
  breaks: true,        // 支持 GitHub 风格的换行
  gfm: true,          // 启用 GitHub 风格的 Markdown
  tables: true,       // 启用表格支持
  pedantic: false,
  sanitize: false,
  smartLists: true,
  smartypants: false
})
```

## 渲染流程

1. **流式输出时**：marked 实时解析 Markdown 内容
2. **表格渲染**：marked 自动处理表格语法，生成标准 HTML
3. **样式增强**：通过正则替换为表格、代码块添加内联样式
4. **动画效果**：表格添加淡入动画，提升用户体验

## 优势

✅ **成熟稳定**：marked.js 是业界标准，经过大量项目验证
✅ **功能完整**：支持所有 Markdown 语法，包括复杂的嵌套结构
✅ **性能优化**：专门为流式渲染优化
✅ **易于维护**：不需要自己维护复杂的解析逻辑
✅ **兼容性好**：与其他大模型平台（ChatGPT、Claude 等）渲染效果一致

## 安装依赖

```bash
cd chat_app_hhw/vue-project
npm install
```

## 构建部署

```bash
npm run build
```

构建后，`marked` 库会自动打包到 `dist` 目录中，部署时只需上传 `dist` 目录即可。

## 打包大小

- **未压缩**：约 50KB
- **压缩后**：约 15-20KB (gzip)

对前端应用影响很小，不会影响加载速度。

