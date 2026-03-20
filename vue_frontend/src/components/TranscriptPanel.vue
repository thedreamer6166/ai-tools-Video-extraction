<template>
  <div class="transcript-card glass-card animate-fade-slide-up">
    <!-- Header -->
    <div class="panel-header">
      <div class="header-left">
        <el-icon :size="18" class="panel-icon"><Microphone /></el-icon>
        <h3 class="panel-title">语音识别原文</h3>
        <el-tag size="small" class="char-tag" v-if="transcript">
          {{ charCount }} 字
        </el-tag>
      </div>
      <div class="header-actions">
        <el-tooltip content="复制全文" placement="top">
          <el-button
            circle size="small" :icon="DocumentCopy"
            @click="copyText"
            class="action-btn"
          />
        </el-tooltip>
        <el-button-group class="view-toggle">
          <el-button size="small" :type="viewMode === 'scroll' ? 'primary' : ''" @click="viewMode = 'scroll'">
            滚动
          </el-button>
          <el-button size="small" :type="viewMode === 'full' ? 'primary' : ''" @click="viewMode = 'full'">
            全文
          </el-button>
        </el-button-group>
      </div>
    </div>

    <!-- 原文内容 -->
    <div class="transcript-body" :class="{ 'is-full': viewMode === 'full' }">
      <p v-if="!transcript" class="empty-hint">
        <el-icon><EditPen /></el-icon>
        语音识别完成后，转录原文将显示在这里...
      </p>
      <div v-else class="transcript-text" ref="textRef">
        {{ transcript }}
      </div>
    </div>

    <!-- 复制成功提示 -->
    <transition name="fade-msg">
      <div v-if="copied" class="copy-toast">
        <el-icon><Check /></el-icon> 已复制到剪贴板
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, shallowRef } from 'vue'
import { DocumentCopy } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const DocumentCopyIcon = shallowRef(DocumentCopy)

const props = defineProps({
  transcript: { type: String, default: '' },
})

const viewMode = ref('scroll')
const copied = ref(false)
const textRef = ref(null)

const charCount = computed(() =>
  props.transcript ? props.transcript.replace(/\s/g, '').length : 0
)

async function copyText() {
  if (!props.transcript) return
  try {
    await navigator.clipboard.writeText(props.transcript)
    copied.value = true
    setTimeout(() => (copied.value = false), 2500)
  } catch {
    ElMessage.error('复制失败，请手动选择文本')
  }
}
</script>

<style scoped>
.transcript-card { padding: 24px 28px; }

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 10px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.panel-icon { color: var(--accent-purple); }

.panel-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.char-tag {
  background: rgba(183,148,244,0.12) !important;
  border-color: rgba(183,148,244,0.25) !important;
  color: var(--accent-purple) !important;
  font-size: 0.72rem !important;
}

.header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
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

.view-toggle :deep(.el-button) {
  background: rgba(255,255,255,0.04) !important;
  border-color: var(--border-subtle) !important;
  color: var(--text-secondary) !important;
  font-size: 0.75rem !important;
  padding: 0 10px !important;
}
.view-toggle :deep(.el-button.el-button--primary) {
  background: rgba(183,148,244,0.2) !important;
  border-color: var(--accent-purple) !important;
  color: var(--accent-purple) !important;
}

.transcript-body {
  background: rgba(0,0,0,0.2);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 16px 18px;
  max-height: 320px;
  overflow-y: auto;
  transition: max-height 0.35s ease;
}
.transcript-body.is-full { max-height: none; }

.empty-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-muted);
  font-size: 0.87rem;
  justify-content: center;
  padding: 24px 0;
}

.transcript-text {
  font-family: 'Inter', sans-serif;
  font-size: 0.9rem;
  line-height: 1.85;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
}

.copy-toast {
  position: absolute;
  bottom: 16px;
  right: 24px;
  background: rgba(104,211,145,0.15);
  border: 1px solid rgba(104,211,145,0.3);
  color: var(--accent-green);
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
