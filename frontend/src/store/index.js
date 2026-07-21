import Vue from 'vue'
import Vuex from 'vuex'
import { hasAdminWorkspace, hasStudentWorkspace } from '../utils/workspace'

Vue.use(Vuex)

const savedUser = JSON.parse(localStorage.getItem('qb_user') || 'null')
const savedBankId = localStorage.getItem('qb_bank_id')

export default new Vuex.Store({
  state: {
    token: localStorage.getItem('qb_token') || '',
    user: savedUser,
    currentBankId: savedBankId ? Number(savedBankId) : null,
    currentBank: null
  },
  mutations: {
    setAuth(state, payload) {
      state.token = payload.token
      state.user = payload
      localStorage.setItem('qb_token', payload.token)
      localStorage.setItem('qb_user', JSON.stringify(payload))
    },
    updateUser(state, payload) {
      state.user = { ...state.user, ...payload }
      localStorage.setItem('qb_user', JSON.stringify(state.user))
    },
    setCurrentBank(state, bank) {
      state.currentBank = bank
      state.currentBankId = bank ? bank.id : null
      if (bank && bank.id) {
        localStorage.setItem('qb_bank_id', bank.id)
      } else {
        localStorage.removeItem('qb_bank_id')
      }
    },
    logout(state) {
      state.token = ''
      state.user = null
      state.currentBankId = null
      state.currentBank = null
      localStorage.removeItem('qb_token')
      localStorage.removeItem('qb_user')
      localStorage.removeItem('qb_bank_id')
    }
  },
  getters: {
    isAdmin: state => state.user && state.user.roleCode === 'ADMIN',
    isManager: state => state.user && state.user.roleCode === 'MANAGER',
    isBackstage: state => hasAdminWorkspace(state.user),
    isStudent: state => hasStudentWorkspace(state.user)
  }
})
