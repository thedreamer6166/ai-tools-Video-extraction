<template>
  <div class="progress-card glass-card animate-fade-slide-up">
    <!-- 标题行 -->
    <div class="progress-header">
      <div class="status-dot" :class="dotClass"></div>
      <span class="status-label">{{ currentMeta.icon }} {{ currentMeta.label }}</span>
      <span class="progress-pct">{{ progress }}%</span>
    </div>

    <!-- 进度条 -->
    <el-progress
      :percentage="progress"
      :status="progressStatus"
      :stroke-width="6"
      :show-text="false"
      class="main-progress"
    />

    <!-- 步骤指示器 -->
    <el-steps :active="activeStep" finish-status="success" class="step-row" size="small">
      <el-step
        v-for="step in steps"
        :key="step.key"
        :title="step.label"
        :icon="activeStep > step.index || status === 'done' ? CheckIcon : step.index === activeStep ? LoadingIcon : ''"
      />
    </el-steps>

    <!-- 当前消息 -->
    <transition name="fade-msg" mode="out-in">
      <p :key="message" class="status-message">
        <span v-if="isProcessing" class="spinner"></span>
        {{ message }}
      </p>
    </transition>

    <!-- 错误提示 -->
    <el-alert
      v-if="status === 'error'"
      :title="message"
      type="error"
      :closable="false"
      show-icon
      class="error-alert"
    />
  </div>
</template>

<script setup>
import { computed, shallowRef } from 'vue'
import { Check, Loading } from '@element-plus/icons-vue'
import { STATUS_META } from '@/composables/useTaskProgress'

const CheckIcon = shallowRef(Check)
const LoadingIcon = shallowRef(Loading)

const props = defineProps({
  status:   { type: String, default: 'pending' },
  progress: { type: Number, default: 0 },
  message:  { type: String, default: '' },
})

const steps = [
  { key: 'downloading',  label: '下载音频', index: 0 },
  { key: 'transcribing', label: '语音识别', index: 1 },
  { key: 'summarizing',  label: 'AI 摘要',  index: 2 },
  { key: 'done',         label: '完成',     index: 3 },
]

const STATUS_STEP = {
  pending: -1, downloading: 0, transcribing: 1,
  summarizing: 2, done: 3, error: -1,
}

const activeStep = computed(() => STATUS_STEP[props.status] ?? -1)

const currentMeta = computed(() => STATUS_META[props.status] ?? STATUS_META['pending'])

const isProcessing = computed(() =>
  ['downloading', 'transcribing', 'summarizing'].includes(props.status)
)

const progressStatus = computed(() => {
  if (props.status === 'done')  return 'success'
  if (props.status === 'error') return 'exception'
  return ''
})

const dotClass = computed(() => ({
  'dot-active':  isProcessing.value,
  'dot-success': props.status === 'done',
  'dot-error':   props.status === 'error',
  'dot-idle':    props.status === 'pending',
}))
</script>

<style scoped>
.progress-card {
  padding: 24px 28px;
}

.progress-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
  transition: background 0.3s;
}
.dot-idle    { background: var(--text-muted); }
.dot-active  { background: var(--accent-blue); animation: pulse-ring 1.5s ease-out infinite; }
.dot-success { background: var(--accent-green); }
.dot-error   { background: var(--accent-red); }

.status-label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-primary);
  flex: 1;
}

.progress-pct {
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--accent-blue);
  font-variant-numeric: tabular-nums;
}

.main-progress {
  margin-bottom: 20px;
}

/* Steps */
.step-row {
  margin-bottom: 18px;
}
:deep(.el-step__line) { background: var(--border-subtle) !important; }

/* Status message */
.status-message {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.84rem;
  color: var(--text-secondary);
  min-height: 20px;
}

.spinner {
  display: inline-block;
  width: 14px;
  height: 14px;
  border: 2px solid rgba(99,179,237,0.2);
  border-top-color: var(--accent-blue);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  flex-shrink: 0;
}

.error-alert {
  margin-top: 12px;
  background: rgba(252,129,129,0.08) !important;
  border-color: rgba(252,129,129,0.2) !important;
}

/* Transitions */
.fade-msg-enter-active,
.fade-msg-leave-active { transition: all 0.2s ease; }
.fade-msg-enter-from   { opacity: 0; transform: translateY(6px); }
.fade-msg-leave-to     { opacity: 0; transform: translateY(-6px); }
</style>
