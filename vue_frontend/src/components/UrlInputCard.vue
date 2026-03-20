<template>
  <div class="url-input-card glass-card animate-fade-slide-up">
    <!-- Header -->
    <div class="card-header">
      <div class="icon-badge">
        <el-icon :size="22"><VideoPlay /></el-icon>
      </div>
      <div>
        <h2 class="card-title">输入视频链接</h2>
        <p class="card-subtitle">支持 YouTube、Bilibili、Twitter/X 等主流平台</p>
      </div>
    </div>

    <!-- URL 输入区 -->
    <div class="input-row">
      <el-input
        v-model="localUrl"
        placeholder="粘贴视频 URL，例如 https://www.youtube.com/watch?v=..."
        size="large"
        clearable
        :disabled="loading"
        @keyup.enter="handleSubmit"
        class="url-input"
      >
        <template #prefix>
          <el-icon class="input-icon"><Link /></el-icon>
        </template>
      </el-input>

      <el-button
        type="primary"
        size="large"
        :loading="loading"
        :disabled="!localUrl.trim() || loading"
        @click="handleSubmit"
        class="submit-btn"
      >
        <template #icon><el-icon><Promotion /></el-icon></template>
        {{ loading ? '处理中...' : '开始提取' }}
      </el-button>
    </div>

    <!-- 高级选项折叠 -->
    <el-collapse v-model="showAdvanced" class="advanced-collapse">
      <el-collapse-item name="adv" title="高级选项">
        <div class="advanced-grid">
          <div class="field-group">
            <label>ASR 识别语言</label>
            <el-select v-model="localLanguage" size="small" :disabled="loading">
              <el-option label="中文 (zh)" value="zh" />
              <el-option label="English (en)" value="en" />
              <el-option label="日本語 (ja)" value="ja" />
              <el-option label="한국어 (ko)" value="ko" />
              <el-option label="Auto Detect" value="auto" />
            </el-select>
          </div>
          <div class="field-group">
            <label>摘要输出语言</label>
            <el-select v-model="localSummaryLang" size="small" :disabled="loading">
              <el-option label="中文" value="中文" />
              <el-option label="English" value="English" />
              <el-option label="日本語" value="日本語" />
            </el-select>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <!-- 平台标签 -->
    <div class="platform-tags">
      <span class="platform-tag">YouTube</span>
      <span class="platform-tag">Bilibili</span>
      <span class="platform-tag">Twitter/X</span>
      <span class="platform-tag">TikTok</span>
      <span class="platform-tag">+ 1000+ 平台</span>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['submit'])

const localUrl = ref('')
const localLanguage = ref('zh')
const localSummaryLang = ref('中文')
const showAdvanced = ref([])

function handleSubmit() {
  const url = localUrl.value.trim()
  if (!url || props.loading) return
  emit('submit', {
    url,
    language: localLanguage.value,
    summaryLanguage: localSummaryLang.value,
  })
}
</script>

<style scoped>
.url-input-card {
  padding: 28px 32px 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 22px;
}

.icon-badge {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(99,179,237,0.2), rgba(183,148,244,0.2));
  border: 1px solid rgba(99,179,237,0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--accent-blue);
  flex-shrink: 0;
}

.card-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 2px;
}

.card-subtitle {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.url-input { flex: 1; }

.submit-btn {
  flex-shrink: 0;
  background: linear-gradient(135deg, #4299e1, #805ad5) !important;
  border: none !important;
  height: 44px !important;
  padding: 0 24px !important;
  font-size: 0.95rem !important;
  transition: all 0.25s ease !important;
}
.submit-btn:not(:disabled):hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(99,179,237,0.35) !important;
}
.submit-btn:not(:disabled):active { transform: translateY(0); }

.input-icon { color: var(--text-muted); }

/* Advanced options */
.advanced-collapse {
  margin-top: 12px;
  background: transparent !important;
  border: none !important;
}
:deep(.el-collapse-item__header) {
  background: transparent !important;
  border: none !important;
  color: var(--text-secondary) !important;
  font-size: 0.82rem !important;
  height: 36px !important;
}
:deep(.el-collapse-item__content) {
  background: transparent !important;
  padding-bottom: 8px !important;
}
:deep(.el-collapse-item__wrap) {
  background: transparent !important;
  border: none !important;
}

.advanced-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  padding-top: 4px;
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-group label {
  font-size: 0.78rem;
  color: var(--text-secondary);
  font-weight: 500;
}

/* Platform tags */
.platform-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle);
}

.platform-tag {
  padding: 3px 10px;
  font-size: 0.75rem;
  color: var(--text-muted);
  background: rgba(255,255,255,0.04);
  border: 1px solid var(--border-subtle);
  border-radius: 99px;
}
</style>
