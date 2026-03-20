/**
 * Frontend API client for the hosted FastAPI backend.
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const DEFAULT_TIMEOUT = 15000

function createTimeoutSignal(timeout = DEFAULT_TIMEOUT) {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeout)

  return {
    signal: controller.signal,
    clear: () => window.clearTimeout(timer),
  }
}

async function requestJson(url, options = {}, timeout = DEFAULT_TIMEOUT) {
  const { signal, clear } = createTimeoutSignal(timeout)

  try {
    const response = await fetch(url, {
      ...options,
      signal,
    })

    if (!response.ok) {
      const err = await response.json().catch(() => ({}))
      throw new Error(err.detail || `请求失败: HTTP ${response.status}`)
    }

    return response.json()
  } finally {
    clear()
  }
}

export async function createTask(url, language = 'zh', summaryLanguage = '中文') {
  return requestJson(
    `${BASE_URL}/api/tasks`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, language, summary_language: summaryLanguage }),
    },
    30000
  )
}

export async function getTaskStatus(taskId) {
  return requestJson(`${BASE_URL}/api/tasks/${taskId}`, {}, 15000)
}

export async function healthCheck(timeout = 12000) {
  const { signal, clear } = createTimeoutSignal(timeout)

  try {
    const response = await fetch(`${BASE_URL}/health`, { signal })
    return response.ok
  } catch {
    return false
  } finally {
    clear()
  }
}
