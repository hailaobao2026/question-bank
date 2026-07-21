import axios from 'axios'
import store from '../store'
import router from '../router'
import { Message } from 'element-ui'

const http = axios.create({
  baseURL: '/api',
  timeout: 30000
})

http.interceptors.request.use(config => {
  if (store.state.token) {
    config.headers.Authorization = `Bearer ${store.state.token}`
  }
  return config
})

http.interceptors.response.use(response => {
  if (response.config.responseType === 'blob') {
    return response
  }
  const body = response.data
  if (body && body.success === false) {
    Message.error(body.message || '请求失败')
    return Promise.reject(new Error(body.message))
  }
  return body.data
}, error => {
  if (error.response && error.response.status === 401) {
    store.commit('logout')
    router.replace('/login')
  }
  const message = error.code === 'ECONNABORTED'
    ? '请求处理时间较长，请稍后重试'
    : (error.message || '网络异常')
  Message.error(message)
  return Promise.reject(error)
})

export default http
