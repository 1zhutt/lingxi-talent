import client from './client'

// ---- 认证 ----
export const login = (username, password) => client.post('/auth/login', { username, password })
export const fetchMe = () => client.get('/auth/me')

// ---- 系统 ----
export const fetchHealth = () => client.get('/health', { timeout: 8000 })
export const fetchLlmLogs = (params) => client.get('/llm-logs', { params })
export const fetchLlmLogSummary = () => client.get('/llm-logs/summary')

// ---- 简历与解析队列 ----
export const fetchResumes = (params) => client.get('/resumes', { params })
export const fetchResumeDetail = (id) => client.get(`/resumes/${id}`)
export const deleteResume = (id) => client.delete(`/resumes/${id}`)
export const fetchQueue = () => client.get('/resumes/queue')
export const retryQueueTask = (taskId) => client.post(`/resumes/queue/${taskId}/retry`)
export const deleteQueueTask = (taskId) => client.delete(`/resumes/queue/${taskId}`)
export const clearQueue = () => client.delete('/resumes/queue')
export const setQueueConcurrency = (concurrency) =>
  client.patch('/resumes/queue/settings', { concurrency })

export const uploadResumes = (files, { jobProfileId, confirmDuplicate } = {}) => {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  if (jobProfileId) form.append('job_profile_id', String(jobProfileId))
  if (confirmDuplicate) form.append('confirm_duplicate', 'true')
  return client.post('/resumes/batch', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// 需要带鉴权头下载，因此走 blob
export const downloadResume = async (id, filename) => {
  const blob = await client.get(`/resumes/${id}/file`, { responseType: 'blob' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename || 'resume'
  a.click()
  URL.revokeObjectURL(url)
}

// ---- 人才画像与标签 ----
export const fetchProfiles = (params) => client.get('/profiles', { params })
export const fetchProfileDetail = (id) => client.get(`/profiles/${id}`)
export const fetchProfileArchive = (id) => client.get(`/profiles/${id}/archive`)
// 画像生成要调本地大模型，长简历实测可达 280s+，单独放宽到 600s 避免临界点误报失败
export const regenerateProfile = (id) =>
  client.post(`/profiles/${id}/regenerate`, null, { timeout: 600000 })
// 按解析记录补生成画像：不要求画像已存在，用于"解析成功但画像缺失"的补救
export const generateProfileForResume = (parsedResumeId) =>
  client.post(`/profiles/generate/${parsedResumeId}`, null, { timeout: 600000 })
export const searchProfiles = (query, topK = 10) =>
  client.post('/profiles/search', { query, top_k: topK })
// AI 解读六维雷达：单人传 1 个 id，对比传 2~4 个；LLM 较慢单独放宽超时
export const interpretProfiles = (profileIds) =>
  client.post('/profiles/interpret', { profile_ids: profileIds }, { timeout: 300000 })

export const fetchTags = (params) => client.get('/tags', { params })
export const createTag = (payload) => client.post('/tags', payload)
export const updateTag = (id, payload) => client.put(`/tags/${id}`, payload)
export const setTagStatus = (id, status) => client.patch(`/tags/${id}/status`, { status })

// ---- 岗位条件 ----
export const fetchJobs = (params) => client.get('/job-profiles', { params })
export const fetchJob = (id) => client.get(`/job-profiles/${id}`)
export const createJob = (payload) => client.post('/job-profiles', payload)
export const updateJob = (id, payload) => client.put(`/job-profiles/${id}`, payload)
export const deleteJob = (id) => client.delete(`/job-profiles/${id}`)
export const setJobStatus = (id, status) => client.patch(`/job-profiles/${id}/status`, { status })
// AI 反向生成 JD
export const generateJobDesc = (jobId) => client.post(`/job-profiles/${jobId}/generate-jd`, null, { timeout: 60000 })
export const generateJobDescDraft = (jobName, extraContext = '') =>
  client.post('/job-profiles/generate-jd', { job_name: jobName, extra_context: extraContext }, { timeout: 60000 })

// ---- 匹配 ----
export const triggerMatch = (jobId, resumeIds) =>
  client.post(`/job-profiles/${jobId}/match`, { resume_ids: resumeIds || null })
export const fetchMatchStatus = (jobId) => client.get(`/job-profiles/${jobId}/match-status`)
export const fetchMatchResults = (params) => client.get('/match-results', { params })
export const fetchMatchSummary = (jobId) =>
  client.get('/match-results/summary', { params: { job_profile_id: jobId } })
export const fetchMatchDetail = (id) => client.get(`/match-results/${id}`)
export const generateInvite = (resultId) =>
  client.post(`/match-results/${resultId}/invite`, null, { timeout: 60000 })

// 面试流程看板
export const fetchPipelineBoard = (jobId) =>
  client.get('/match-results/pipeline', { params: { job_profile_id: jobId } })
export const updatePipelineStatus = (resultId, status) =>
  client.patch(`/match-results/${resultId}/pipeline`, { status })

// 导出匹配名单（带鉴权，走 blob）
export const downloadMatchExport = async (jobId, passed) => {
  const blob = await client.get('/match-results/export', {
    params: { job_profile_id: jobId, passed },
    responseType: 'blob',
  })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `match_results_${jobId}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// ---- 智能评测 ----
// 为画像发起测评（组卷）：默认每个维度抽 1 题；beta 控制测评分在能力指数中的占比
export const createAssessment = (profileId, { perDimension = 1, beta = 0.7, dimensions } = {}) => {
  const params = { per_dimension: perDimension, beta }
  if (dimensions) params.dimensions = dimensions
  return client.post(`/profiles/${profileId}/assessments`, null, { params })
}
export const fetchAssessment = (id) => client.get(`/assessments/${id}`)
// 提交答案：answers 形如 { question_id: "A" 或 "答案文本" }
export const submitAssessment = (id, answers) =>
  client.post(`/assessments/${id}/submit`, { answers })

// ---- 题库管理 ----
export const fetchQuestions = (params) => client.get('/questions', { params })
export const createQuestion = (payload) => client.post('/questions', payload)
export const updateQuestion = (id, payload) => client.put(`/questions/${id}`, payload)
export const deleteQuestion = (id) => client.delete(`/questions/${id}`)
