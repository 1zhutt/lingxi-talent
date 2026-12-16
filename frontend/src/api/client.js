import axios from 'axios'

const TOKEN_KEY = 'airencai_token'
const USER_KEY = 'airencai_user'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const getUser = () => {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}
export const setSession = (token, user) => {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user || {}))
}
export const clearSession = () => {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

const client = axios.create({ baseURL: '/api', timeout: 120000 })

client.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 统一拆包：后端固定返回 {code, message, data}，业务层只拿 data
client.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code !== 0) {
        const err = new Error(body.message || '请求失败')
        err.code = body.code
        return Promise.reject(err)
      }
      return body.data
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      clearSession()
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    const msg =
      (error.code === 'ECONNABORTED'
        ? 'AI 生成请求超时，后台可能仍在继续处理，请稍后刷新确认结果'
        : null) ||
      error.response?.data?.message ||
      (status === 503 ? 'AI 服务暂不可用，请稍后重试' : error.message) ||
      '网络异常'
    return Promise.reject(new Error(msg))
  }
)

export default client
