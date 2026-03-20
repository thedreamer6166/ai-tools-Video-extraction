<template>
  <div class="app-root" :class="{ dark: true }">
    <header class="navbar">
      <div class="navbar-inner">
        <div class="brand">
          <div class="brand-logo">
            <el-icon :size="20"><Film /></el-icon>
          </div>
          <span class="brand-name">VideoScope<span class="brand-ai"> AI</span></span>
        </div>
        <div class="navbar-status">
          <span class="status-indicator" :class="backendIndicatorClass"></span>
          <span class="status-text">{{ backendStatusText }}</span>
        </div>
      </div>
    </header>

    <main class="app-main">
      <section class="hero">
        <h1 class="hero-title">
          <span class="gradient-text">AI 视频内容提取</span>
          <br />与智能总结
        </h1>
        <p class="hero-sub">
          视频链接输入 -> 下载音频 -> 语音识别 -> AI 摘要生成<br />
          支持 1000+ 视频平台，默认使用 <code>qwen-max-latest</code>
        </p>
      </section>

      <div class="content-wrapper">
        <UrlInputCard :loading="isProcessing" @submit="handleSubmit" />

        <transition name="panel-enter">
          <div v-if="showBackendHint" class="backend-hint" :class="backendState">
            <strong>{{ backendHintTitle }}</strong>
            <span>{{ backendHintText }}</span>
          </div>
        </transition>

        <transition name="panel-enter">
          <ProgressTracker
            v-if="showProgress"
            :status="currentTask.status"
            :progress="currentTask.progress"
            :message="currentTask.message"
          />
        </transition>

        <transition name="panel-enter">
          <div v-if="showResults" class="result-banner glow-blue">
            <div class="result-banner-icon">AI</div>
            <div class="result-banner-copy">
              <strong>摘要结果已生成</strong>
              <span>{{ resultBannerText }}</span>
            </div>
          </div>
        </transition>

        <transition name="panel-enter">
          <div v-if="showResults" class="results-grid">
            <TranscriptPanel :transcript="currentTask.transcript" />
            <SummaryCard
              :summary="currentTask.summary"
              :model-used="currentTask.model_used"
              :used-fallback="usedFallback"
            />
          </div>
        </transition>

        <transition name="panel-enter">
          <div v-if="isFinished" class="restart-bar">
            <el-button @click="handleReset" :icon="RefreshIcon" size="large" class="restart-btn">
              再处理一个视频
            </el-button>
          </div>
        </transition>
      </div>
    </main>

    <footer class="app-footer">
      <p>Powered by <strong>yt-dlp</strong> · <strong>DashScope ASR</strong> · <strong>qwen-max-latest</strong></p>
    </footer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, shallowRef, unref } from 'vue'
import { Film, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

import UrlInputCard from '@/components/UrlInputCard.vue'
import ProgressTracker from '@/components/ProgressTracker.vue'
import TranscriptPanel from '@/components/TranscriptPanel.vue'
import SummaryCard from '@/components/SummaryCard.vue'

import { createTask, healthCheck } from '@/services/api.js'
import { useTaskProgress } from '@/composables/useTaskProgress.js'

const RefreshIcon = shallowRef(Refresh)

const backendState = ref('checking')

const { taskState, connect, reset } = useTaskProgress()

const currentTask = computed(() => unref(taskState))

const isProcessing = computed(() =>
  ['pending', 'downloading', 'transcribing', 'summarizing'].includes(currentTask.value.status)
)

const showProgress = computed(() => currentTask.value.status !== null)

const showResults = computed(() =>
  currentTask.value.status === 'done' &&
  Boolean(currentTask.value.transcript || currentTask.value.summary)
)

const isFinished = computed(() => ['done', 'error'].includes(currentTask.value.status))

const usedFallback = computed(() => {
  if (!currentTask.value.model_used) return false
  return currentTask.value.model_used !== 'qwen-max-latest'
})

const backendIndicatorClass = computed(() => {
  if (backendState.value === 'ready') return 'ok'
  if (backendState.value === 'waking' || backendState.value === 'checking') return 'warming'
  return 'err'
})

const backendStatusText = computed(() => {
  if (backendState.value === 'ready') return '后端服务正常'
  if (backendState.value === 'waking') return '后端服务唤醒中'
  if (backendState.value === 'checking') return '正在检测后端状态'
  return '后端连接异常'
})

const showBackendHint = computed(() =>
  ['waking', 'error'].includes(backendState.value) && !showProgress.value
)

const backendHintTitle = computed(() => {
  if (backendState.value === 'waking') return '后端正在唤醒'
  return '后端暂时不可用'
})

const backendHintText = computed(() => {
  if (backendState.value === 'waking') {
    return 'Render 免费实例首次访问可能需要十几秒唤醒，提交任务时我们会继续自动尝试。'
  }
  return '请稍后重试；如果你刚打开页面，这通常是 Render 免费实例冷启动造成的。'
})

const resultBannerText = computed(() => {
  if (currentTask.value.summary && currentTask.value.transcript) {
    return '摘要和转写内容都已经准备好，可以直接查看和复制。'
  }
  if (currentTask.value.summary) {
    return 'AI 摘要已返回，转写内容可能仍在补充中。'
  }
  if (currentTask.value.transcript) {
    return '转写内容已返回，摘要内容可能仍在补充中。'
  }
  return '结果已生成。'
})

function sleep(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}

async function checkBackendHealth({ retries = 0, silent = false } = {}) {
  backendState.value = silent ? 'checking' : 'waking'

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    const ok = await healthCheck()
    if (ok) {
      backendState.value = 'ready'
      return true
    }

    if (attempt < retries) {
      backendState.value = 'waking'
      await sleep(2500)
    }
  }

  backendState.value = 'error'
  return false
}

onMounted(async () => {
  await checkBackendHealth({ retries: 1, silent: true })
})

async function handleSubmit({ url, language, summaryLanguage }) {
  reset()

  if (backendState.value !== 'ready') {
    await checkBackendHealth({ retries: 1 })
  }

  try {
    const { task_id } = await createTask(url, language, summaryLanguage)
    backendState.value = 'ready'
    ElMessage.success({ message: '任务创建成功', duration: 2000 })
    await connect(task_id)
  } catch (err) {
    backendState.value = 'error'
    ElMessage.error(`提交失败：${err.message}。如果你刚打开页面，请等待后端唤醒后再试。`)
  }
}

function handleReset() {
  reset()
}
</script>

<style scoped>
.app-root {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  position: relative;
  z-index: 1;
}

.navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  background: rgba(13, 17, 23, 0.85);
  border-bottom: 1px solid var(--border-subtle);
}

.navbar-inner {
  max-width: 980px;
  margin: 0 auto;
  padding: 0 24px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-logo {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, rgba(99, 179, 237, 0.25), rgba(183, 148, 244, 0.2));
  border: 1px solid rgba(99, 179, 237, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--accent-blue);
}

.brand-name {
  font-size: 1.1rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.3px;
}

.brand-ai {
  background: var(--gradient-accent);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.navbar-status {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-indicator.ok {
  background: var(--accent-green);
  animation: pulse-ring 2s ease-out infinite;
}

.status-indicator.warming {
  background: #f6ad55;
  box-shadow: 0 0 0 6px rgba(246, 173, 85, 0.14);
}

.status-indicator.err {
  background: var(--accent-red);
}

.status-text {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.app-main {
  flex: 1;
  padding: 48px 24px 64px;
}

.hero {
  text-align: center;
  margin-bottom: 40px;
}

.hero-title {
  font-size: clamp(2rem, 5vw, 3rem);
  font-weight: 900;
  line-height: 1.15;
  letter-spacing: -1px;
  margin-bottom: 16px;
  color: var(--text-primary);
}

.hero-sub {
  font-size: 0.95rem;
  color: var(--text-secondary);
  line-height: 1.7;
  max-width: 520px;
  margin: 0 auto;
}

.hero-sub code {
  background: rgba(99, 179, 237, 0.12);
  border: 1px solid rgba(99, 179, 237, 0.2);
  padding: 1px 7px;
  border-radius: 4px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85em;
  color: var(--accent-blue);
}

.content-wrapper {
  max-width: 940px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.backend-hint {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 18px;
  border-radius: 16px;
  border: 1px solid transparent;
}

.backend-hint strong {
  font-size: 0.94rem;
  color: var(--text-primary);
}

.backend-hint span {
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.6;
}

.backend-hint.waking {
  background: rgba(246, 173, 85, 0.08);
  border-color: rgba(246, 173, 85, 0.24);
}

.backend-hint.error {
  background: rgba(245, 101, 101, 0.08);
  border-color: rgba(245, 101, 101, 0.22);
}

.results-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.result-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(99, 179, 237, 0.14), rgba(183, 148, 244, 0.12));
  border: 1px solid rgba(99, 179, 237, 0.22);
}

.result-banner-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.9rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  color: var(--text-primary);
  background: var(--gradient-accent);
  flex-shrink: 0;
}

.result-banner-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.result-banner-copy strong {
  color: var(--text-primary);
  font-size: 0.96rem;
}

.result-banner-copy span {
  color: var(--text-secondary);
  font-size: 0.82rem;
}

@media (max-width: 768px) {
  .results-grid {
    grid-template-columns: 1fr;
  }

  .navbar-inner {
    padding: 0 16px;
  }

  .status-text {
    display: none;
  }
}

.restart-bar {
  display: flex;
  justify-content: center;
  padding: 8px 0;
}

.restart-btn {
  background: rgba(255, 255, 255, 0.04) !important;
  border-color: var(--border-subtle) !important;
  color: var(--text-secondary) !important;
  transition: var(--transition) !important;
}

.restart-btn:hover {
  border-color: var(--accent-blue) !important;
  color: var(--accent-blue) !important;
  background: rgba(99, 179, 237, 0.06) !important;
}

.app-footer {
  text-align: center;
  padding: 20px;
  font-size: 0.78rem;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
}

.panel-enter-enter-active {
  animation: fadeSlideUp 0.4s ease both;
}

.panel-enter-leave-active {
  transition: opacity 0.2s, transform 0.2s;
}

.panel-enter-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
