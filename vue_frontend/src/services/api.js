/**
 * API 服务层 - HTTP 请求封装
 * 负责创建任务、查询任务状态等 REST 操作
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

/**
 * 创建视频提取任务
 * @param {string} url - 视频 URL
 * @param {string} language - ASR 语言代码 (默认 'zh')
 * @param {string} summaryLanguage - 摘要输出语言 (默认 '中文')
 * @returns {Promise<{task_id: string, message: string}>}
 */
export async function createTask(url, language = 'zh', summaryLanguage = '中文') {
  const response = await fetch(`${BASE_URL}/api/tasks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, language, summary_language: summaryLanguage }),
  })

  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err.detail || `请求失败: HTTP ${response.status}`)
  }

  return response.json()
}

/**
 * HTTP 轮询查询任务状态（WebSocket 断线时的降级方案）
 * @param {string} taskId
 * @returns {Promise<Object>} 任务状态对象
 */
export async function getTaskStatus(taskId) {
  const response = await fetch(`${BASE_URL}/api/tasks/${taskId}`)
  if (!response.ok) {
    throw new Error(`查询任务失败: HTTP ${response.status}`)
  }
  return response.json()
}

/**
 * 检查后端健康状态
 */
export async function healthCheck() {
  const response = await fetch(`${BASE_URL}/health`)
  return response.ok
}
