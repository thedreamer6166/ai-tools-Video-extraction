import { ref, readonly } from 'vue'
import { getTaskStatus } from '@/services/api.js'

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000'

export const TaskStatus = {
  PENDING: 'pending',
  DOWNLOADING: 'downloading',
  TRANSCRIBING: 'transcribing',
  SUMMARIZING: 'summarizing',
  DONE: 'done',
  ERROR: 'error',
}

export const STATUS_META = {
  pending: { label: '等待处理', icon: '⏳', step: 0 },
  downloading: { label: '下载音频中', icon: '📥', step: 1 },
  transcribing: { label: '语音识别中', icon: '🎙️', step: 2 },
  summarizing: { label: 'AI 摘要生成中', icon: '🤖', step: 3 },
  done: { label: '处理完成', icon: '✅', step: 4 },
  error: { label: '处理失败', icon: '❌', step: -1 },
}

const INITIAL_TASK_STATE = {
  task_id: null,
  status: null,
  progress: 0,
  message: '',
  transcript: null,
  summary: null,
  model_used: null,
  error: null,
}

export function useTaskProgress() {
  const isConnected = ref(false)
  const taskState = ref({ ...INITIAL_TASK_STATE })

  let ws = null
  let reconnectTimer = null
  let reconnectAttempts = 0
  let pollTimer = null
  let activeTaskId = null

  const MAX_RECONNECT = 3
  const RECONNECT_DELAY = 2000
  const RESULT_POLL_DELAY = 2000
  const MAX_RESULT_POLLS = 10

  function connect(taskId) {
    return new Promise((resolve, reject) => {
      disconnect()
      reconnectAttempts = 0
      activeTaskId = taskId
      _createConnection(taskId, resolve, reject)
    })
  }

  function _createConnection(taskId, resolveOuter, rejectOuter) {
    const url = `${WS_BASE_URL}/ws/tasks/${taskId}`
    ws = new WebSocket(url)

    ws.onopen = () => {
      isConnected.value = true
      reconnectAttempts = 0
      console.log(`[WS] 已连接 ${url}`)
      resolveOuter?.()
      resolveOuter = null
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'ping') return

        _mergeTaskState(data)

        const resultsReady = Boolean(taskState.value.summary || taskState.value.transcript)
        const isFinished = [TaskStatus.DONE, TaskStatus.ERROR].includes(data.status)

        if (resultsReady && data.status !== TaskStatus.DONE) {
          _mergeTaskState({
            status: TaskStatus.DONE,
            progress: 100,
            message: data.message || '结果已生成',
          })
        }

        if (isFinished || resultsReady) {
          stopPolling()
          setTimeout(() => disconnect(), 500)
        }
      } catch (e) {
        console.warn('[WS] 消息解析失败:', event.data)
      }
    }

    ws.onerror = () => {
      console.error('[WS] 连接错误')
      rejectOuter?.(new Error('WebSocket 连接失败'))
      rejectOuter = null
    }

    ws.onclose = (event) => {
      isConnected.value = false
      console.log(`[WS] 连接关闭 code=${event.code}`)

      const status = taskState.value.status
      const resultsReady = Boolean(taskState.value.summary || taskState.value.transcript)
      const shouldReconnect =
        event.code !== 1000 &&
        status !== TaskStatus.DONE &&
        status !== TaskStatus.ERROR &&
        reconnectAttempts < MAX_RECONNECT

      if (shouldReconnect) {
        reconnectAttempts++
        reconnectTimer = setTimeout(
          () => _createConnection(taskId, resolveOuter, rejectOuter),
          RECONNECT_DELAY * reconnectAttempts,
        )
        return
      }

      if (!resultsReady && activeTaskId) {
        startPolling(activeTaskId)
      }
    }
  }

  function _mergeTaskState(patch) {
    taskState.value = { ...taskState.value, ...patch }
  }

  function startPolling(taskId) {
    stopPolling()

    let attempts = 0

    const poll = async () => {
      attempts++
      try {
        const data = await getTaskStatus(taskId)
        _mergeTaskState(data)

        const resultsReady = Boolean(data.summary || data.transcript)
        const isFinished = [TaskStatus.DONE, TaskStatus.ERROR].includes(data.status)

        if (resultsReady && data.status !== TaskStatus.DONE) {
          _mergeTaskState({
            status: TaskStatus.DONE,
            progress: 100,
            message: data.message || '结果已生成',
          })
        }

        if (resultsReady || isFinished || attempts >= MAX_RESULT_POLLS) {
          stopPolling()
          return
        }
      } catch (error) {
        console.warn('[HTTP] 任务状态轮询失败:', error)
        if (attempts >= MAX_RESULT_POLLS) {
          stopPolling()
          return
        }
      }

      pollTimer = setTimeout(poll, RESULT_POLL_DELAY)
    }

    pollTimer = setTimeout(poll, RESULT_POLL_DELAY)
  }

  function stopPolling() {
    clearTimeout(pollTimer)
    pollTimer = null
  }

  function disconnect() {
    clearTimeout(reconnectTimer)
    stopPolling()
    if (ws) {
      ws.close(1000, 'client disconnect')
      ws = null
    }
    isConnected.value = false
  }

  function reset() {
    disconnect()
    activeTaskId = null
    taskState.value = { ...INITIAL_TASK_STATE }
  }

  return {
    taskState: readonly(taskState),
    isConnected: readonly(isConnected),
    connect,
    disconnect,
    reset,
  }
}
