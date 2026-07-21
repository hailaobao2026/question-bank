import http from './http'
import store from '../store'

export const login = data => http.post('/auth/login', data)
export const changePassword = data => http.post('/auth/change-password', data)
export const updateProfile = data => http.post('/auth/profile', data)
export const fetchAiTokenStatus = () => http.get('/auth/ai-token')
export const saveAiToken = data => http.post('/auth/ai-token', data)
export const clearAiToken = () => http.delete('/auth/ai-token')
export const fetchUsers = params => http.get('/users', { params })
export const saveUser = data => data.id ? http.put(`/users/${data.id}`, data) : http.post('/users', data)
export const deleteUser = id => http.delete(`/users/${id}`)
export const resetUserPassword = id => http.post(`/users/${id}/reset-password`)
export const fetchMyPermissions = () => http.get('/permissions/my')
export const fetchRoles = params => http.get('/admin/roles', { params })
export const fetchRoleOptions = () => http.get('/options/roles')
export const fetchTenantOptions = () => http.get('/options/tenants')
export const fetchTenants = params => http.get('/admin/tenants', { params })
export const saveTenant = data => data.id ? http.put(`/admin/tenants/${data.id}`, data) : http.post('/admin/tenants', data)
export const deleteTenant = id => http.delete(`/admin/tenants/${id}`)
export const saveRole = data => data.id ? http.put(`/admin/roles/${data.id}`, data) : http.post('/admin/roles', data)
export const deleteRole = id => http.delete(`/admin/roles/${id}`)
export const fetchFunctions = params => http.get('/admin/functions', { params })
export const fetchFunctionOptions = () => http.get('/options/functions')
export const saveFunction = data => data.id ? http.put(`/admin/functions/${data.id}`, data) : http.post('/admin/functions', data)
export const deleteFunction = id => http.delete(`/admin/functions/${id}`)
export const fetchMenus = () => http.get('/admin/menus')
export const fetchMyMenus = type => http.get('/menus/my', { params: { type } })
export const saveMenu = data => data.id ? http.put(`/admin/menus/${data.id}`, data) : http.post('/admin/menus', data)
export const deleteMenu = id => http.delete(`/admin/menus/${id}`)
export const fetchOperationLogs = params => http.get('/admin/operation-logs', { params })
export const fetchAdminNotices = params => http.get('/admin/notices', { params })
export const saveAdminNotice = data => data.id ? http.put(`/admin/notices/${data.id}`, data) : http.post('/admin/notices', data)
export const deleteAdminNotice = id => http.delete(`/admin/notices/${id}`)
export const fetchNotices = () => http.get('/notices')
export const fetchNoticeDetail = id => http.get(`/notices/${id}`)
export const fetchQuestionBanks = params => http.get('/question-banks', { params })
export const fetchDashboardSummary = () => http.get('/admin/dashboard/summary')
export const saveQuestionBank = data => data.id ? http.put(`/question-banks/${data.id}`, data) : http.post('/question-banks', data)
export const deleteQuestionBank = id => http.delete(`/question-banks/${id}`)
export const fetchUserQuestionBanks = userId => http.get(`/question-banks/users/${userId}`)
export const saveUserQuestionBanks = (userId, bankIds) => http.post(`/question-banks/users/${userId}`, bankIds)
export const exportAdminModule = module => http.get(`/admin/export/${module}`, { responseType: 'blob' })
export const fetchKnowledgePoints = params => http.get('/knowledge-points', { params })
export const saveKnowledgePoint = data => data.id ? http.put(`/knowledge-points/${data.id}`, data) : http.post('/knowledge-points', data)
export const deleteKnowledgePoint = id => http.delete(`/knowledge-points/${id}`)
export const fetchQuestions = params => http.get('/questions', { params })
export const saveQuestion = data => data.id ? http.put(`/questions/${data.id}`, data) : http.post('/questions', data)
export const deleteQuestion = id => http.delete(`/questions/${id}`)
export const uploadQuestionAnalysisVideo = (file, metadata) => {
  const form = new FormData()
  form.append('file', file)
  form.append('durationSeconds', metadata.durationSeconds)
  form.append('width', metadata.width)
  form.append('height', metadata.height)
  return http.post('/questions/analysis-video', form, {
    timeout: 120000
  })
}
export const generateAiQuestions = data => http.post('/questions/generate-ai', data, { timeout: 60000 })
export const downloadQuestionImportTemplate = () => http.get('/questions/import-template', { responseType: 'blob' })
export const importQuestions = (file, bankId) => {
  const form = new FormData()
  form.append('file', file)
  if (bankId) form.append('bankId', bankId)
  return http.post('/questions/import', form, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}
export const fetchPapers = params => http.get('/papers', { params })
export const savePaper = data => data.id ? http.put(`/papers/${data.id}`, data) : http.post('/papers', data)
export const deletePaper = id => http.delete(`/papers/${id}`)
export const generatePaper = data => http.post('/papers/generate', data)
export const generateAiPaper = data => http.post('/papers/generate-ai', data, { timeout: 30000 })
export const fetchAiQuestionAnswer = questionId => http.post('/ai/question-answer', { questionId })
export const fetchAiScoreAnalysis = examRecordId => http.post('/ai/score-analysis', examRecordId ? { examRecordId } : null, { timeout: 30000 })
export const fetchAiChatSessions = () => http.get('/ai-chat/sessions')
export const createAiChatSession = data => http.post('/ai-chat/sessions', data)
export const deleteAiChatSession = id => http.delete(`/ai-chat/sessions/${id}`)
export const fetchAiChatMessages = id => http.get(`/ai-chat/sessions/${id}/messages`)
export const sendAiChatMessage = data => http.post('/ai-chat/messages', data, { timeout: 60000 })
export const streamAiChatMessage = async (data, onEvent) => {
  const headers = {
    'Content-Type': 'application/json',
    Accept: 'text/event-stream'
  }
  if (store.state.token) {
    headers.Authorization = `Bearer ${store.state.token}`
  }
  const response = await fetch('/api/ai-chat/messages/stream', {
    method: 'POST',
    headers,
    body: JSON.stringify(data)
  })
  if (!response.ok) {
    throw new Error(await response.text() || `请求失败：${response.status}`)
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const frames = buffer.split(/\n\n/)
    buffer = frames.pop() || ''
    frames.forEach(frame => {
      const dataLines = frame.split('\n')
        .filter(line => line.startsWith('data:'))
        .map(line => line.replace(/^data:\s?/, ''))
      if (!dataLines.length) return
      try {
        onEvent(JSON.parse(dataLines.join('\n')))
      } catch (e) {
        // 忽略无法解析的心跳或异常帧，避免中断正在输出的回答。
      }
    })
  }
  buffer += decoder.decode()
  if (buffer.trim()) {
    const dataLines = buffer.split('\n')
      .filter(line => line.startsWith('data:'))
      .map(line => line.replace(/^data:\s?/, ''))
    if (dataLines.length) {
      try {
        onEvent(JSON.parse(dataLines.join('\n')))
      } catch (e) {
        // 最后一帧不完整时交给服务端的 done 事件兜底。
      }
    }
  }
}
export const fetchQuestionComments = questionId => http.get('/question-comments', { params: { questionId } })
export const saveQuestionComment = data => http.post('/question-comments', data)
export const updateQuestionCommentVisibility = (id, visibility) => http.put(`/question-comments/${id}/visibility`, { visibility })
export const deleteQuestionComment = id => http.delete(`/question-comments/${id}`)
export const fetchPracticeQuestions = params => http.get('/practice/questions', { params })
export const submitPractice = data => http.post('/practice/submit', data)
export const startExam = paperId => http.post('/exams/start', null, { params: { paperId } })
export const submitExam = (id, data) => http.post(`/exams/${id}/submit`, data)
export const fetchExamRecords = () => http.get('/exams/records')
export const deleteExamRecord = id => http.delete(`/exams/records/${id}`)
export const clearExamRecords = () => http.delete('/exams/records')
export const fetchExamReview = id => http.get(`/exams/${id}/review`)
export const fetchWrongQuestions = () => http.get('/wrong-questions')
export const fetchWrongQuestionDetail = id => http.get(`/wrong-questions/${id}`)
export const addWrongQuestion = questionId => http.post(`/wrong-questions/questions/${questionId}`)
export const markWrongMastered = id => http.post(`/wrong-questions/${id}/mastered`)
export const deleteWrongQuestion = id => http.delete(`/wrong-questions/${id}`)
export const clearWrongQuestions = () => http.delete('/wrong-questions')
export const fetchRecommendation = params => http.get('/recommendations/next-practice', { params })
export const fetchStudentOverview = () => http.get('/statistics/student-overview')
export const fetchAdminExamTasks = params => http.get('/admin/exam-tasks', { params })
export const fetchAdminExamTask = id => http.get(`/admin/exam-tasks/${id}`)
export const fetchExamTaskCandidates = paperId => http.get('/admin/exam-tasks/candidates', { params: { paperId } })
export const saveExamTask = data => data.id ? http.put(`/admin/exam-tasks/${data.id}`, data) : http.post('/admin/exam-tasks', data)
export const publishExamTask = id => http.post(`/admin/exam-tasks/${id}/publish`)
export const closeExamTask = id => http.post(`/admin/exam-tasks/${id}/close`)
export const deleteExamTask = id => http.delete(`/admin/exam-tasks/${id}`)
export const fetchExamTaskReport = id => http.get(`/admin/exam-tasks/${id}/report`)
export const generateExamTaskAiReport = id => http.post(`/admin/exam-tasks/${id}/ai-report`, null, { timeout: 60000 })
export const fetchMyExamTasks = (markRead = false) => http.get('/exam-tasks/my', { params: { markRead } })
export const startExamTask = id => http.post(`/exam-tasks/${id}/start`)
export const submitExamTask = (id, data) => http.post(`/exam-tasks/records/${id}/submit`, data)
export const saveExamTaskDraft = (id, data) => http.put(`/exam-tasks/records/${id}/draft`, data)
export const fetchExamTaskReview = id => http.get(`/exam-tasks/records/${id}/review`)
