import { fetchAiTokenStatus } from '../api'

export async function ensureAiReady(vm, requiresRemote = true) {
  if (!requiresRemote) return true
  const status = await fetchAiTokenStatus()
  vm.$store.commit('updateUser', {
    aiEnabled: status.aiEnabled ? 1 : 0,
    aiUsePersonalToken: status.personalMode ? 1 : 0,
    aiTokenConfigured: !!status.configured
  })
  if (!status.aiEnabled) {
    vm.$message.warning('当前账号未开通 AI 功能')
    return false
  }
  if (status.personalMode && !status.configured) {
    vm.$message.warning('请先配置个人 DeepSeek Token')
    vm.$root.$emit('open-ai-token-config')
    return false
  }
  return true
}
