<template>
  <div class="summary-card glass-card animate-fade-slide-up glow-purple">
    <!-- Header with model badge -->
    <div class="summary-header">
      <div class="header-left">
        <div class="ai-icon-badge">
          <el-icon :size="20"><MagicStick /></el-icon>
        </div>
        <div>
          <h3 class="panel-title">AI 内容摘要</h3>
          <div class="model-info" v-if="modelUsed">
            <span class="model-dot"></span>
            <span class="model-name">{{ modelUsed }}</span>
            <el-tag v-if="usedFallback" size="small" type="warning" class="fallback-tag">
              降级模型
            </el-tag>
          </div>
        </div>
      </div>
      <div class="header-actions" v-if="summary">
        <el-tooltip content="复制摘要" placement="top">
          <el-button circle size="small" :icon="DocumentCopyIcon" @click="copySummary" class="action-btn" />
        </el-tooltip>
      </div>
    </div>

    <!-- 摘要内容区 -->
    <div class="summary-body">
      <!-- 空状态 -->
      <div v-if="!summary" class="empty-state">
        <div class="empty-orbit animate-float">
          <el-icon :size="36" class="empty-icon"><MagicStick /></el-icon>
        </div>
        <p class="empty-title">等待 AI 生成摘要</p>
        <p class="empty-desc">语音识别完成后，AI 将自动生成结构化内容摘要</p>
      </div>

      <!-- Markdown 渲染内容 -->
      <div
        v-else
        class="markdown-content"
        v-html="renderedSummary"
      ></div>
    </div>

    <!-- 复制成功 toast -->
    <transition name="fade-msg">
      <div v-if="copied" class="copy-toast">
        <el-icon><Check /></el-icon> 摘要已复制
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed, ref, shallowRef } from 'vue'
import MarkdownIt from 'markdown-it'
import { DocumentCopy } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const DocumentCopyIcon = shallowRef(DocumentCopy)
const md = new MarkdownIt({ breaks: true, linkify: true })

const props = defineProps({
  summary:     { type: String, default: '' },
  modelUsed:   { type: String, default: '' },
  usedFallback: { type: Boolean, default: false },
})

const copied = ref(false)

const renderedSummary = computed(() =>
  props.summary ? md.render(props.summary) : ''
)

async function copySummary() {
  if (!props.summary) return
  try {
    await navigator.clipboard.writeText(props.summary)
    copied.value = true
    setTimeout(() => (copied.value = false), 2500)
  } catch {
    ElMessage.error('复制失败')
  }
}
</script>

<style scoped>
.summary-card {
  padding: 24px 28px;
  position: relative;
  overflow: hidden;
}

/* Subtle top accent line */
.summary-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: var(--gradient-accent);
  border-radius: var(--radius-card) var(--radius-card) 0 0;
}

.summary-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 20px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.ai-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(183,148,244,0.25), rgba(99,179,237,0.15));
  border: 1px solid rgba(183,148,244,0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--accent-purple);
  flex-shrink: 0;
}

.panel-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.model-info {
  display: flex;
  align-items: center;
  gap: 6px;
}

.model-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent-green);
  animation: pulse-ring 2s ease-out infinite;
}

.model-name {
  font-size: 0.75rem;
  color: var(--text-muted);
  font-family: 'JetBrains Mono', monospace;
}

.fallback-tag {
  font-size: 0.7rem !important;
  padding: 0 6px !important;
}

.action-btn {
  background: rgba(255,255,255,0.05) !important;
  border-color: var(--border-subtle) !important;
  color: var(--text-secondary) !important;
}
.action-btn:hover {
  color: var(--accent-purple) !important;
  border-color: var(--accent-purple) !important;
}

/* Empty state */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
  text-align: center;
}

.empty-orbit {
  width: 72px; height: 72px;
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(183,148,244,0.12), rgba(99,179,237,0.08));
  border: 1px solid rgba(183,148,244,0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
}

.empty-icon { color: var(--accent-purple); opacity: 0.7; }

.empty-title {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.empty-desc {
  font-size: 0.82rem;
  color: var(--text-muted);
  max-width: 280px;
  line-height: 1.5;
}

/* Markdown content styles */
.markdown-content {
  font-size: 0.9rem;
  line-height: 1.85;
  color: var(--text-secondary);
}

.markdown-content :deep(h2) {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  margin: 18px 0 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  gap: 8px;
}
.markdown-content :deep(h2::before) {
  content: '';
  display: inline-block;
  width: 3px; height: 16px;
  background: var(--gradient-accent);
  border-radius: 2px;
}

.markdown-content :deep(ul), .markdown-content :deep(ol) {
  padding-left: 20px;
  margin: 8px 0;
}

.markdown-content :deep(li) {
  margin: 5px 0;
  color: var(--text-secondary);
}

.markdown-content :deep(li::marker) { color: var(--accent-purple); }

.markdown-content :deep(p) { margin: 8px 0; }

.markdown-content :deep(strong) {
  color: var(--text-primary);
  font-weight: 600;
}

.markdown-content :deep(hr) {
  border: none;
  border-top: 1px solid var(--border-subtle);
  margin: 16px 0;
}

.markdown-content :deep(code) {
  background: rgba(183,148,244,0.1);
  border: 1px solid rgba(183,148,244,0.2);
  border-radius: 4px;
  padding: 1px 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85em;
  color: var(--accent-purple);
}

/* Copy toast */
.copy-toast {
  position: absolute;
  bottom: 16px; right: 24px;
  background: rgba(183,148,244,0.15);
  border: 1px solid rgba(183,148,244,0.3);
  color: var(--accent-purple);
  font-size: 0.8rem;
  padding: 6px 14px;
  border-radius: 99px;
  display: flex;
  align-items: center;
  gap: 6px;
  pointer-events: none;
}

.fade-msg-enter-active, .fade-msg-leave-active { transition: opacity 0.3s; }
.fade-msg-enter-from, .fade-msg-leave-to { opacity: 0; }
</style>
