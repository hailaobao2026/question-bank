<template>
  <div class="user-menu">
    <el-dropdown trigger="click" @command="handleCommand">
      <button class="user-trigger" type="button">
        <el-avatar :size="34" :src="avatarSrc" icon="el-icon-user-solid" />
        <span class="user-name">{{ displayName }}</span>
        <i class="el-icon-arrow-down" />
      </button>
      <el-dropdown-menu slot="dropdown" class="user-dropdown">
        <el-dropdown-item v-if="canSwitchWorkspace" command="workspace">
          <i :class="workspaceIcon" /> {{ workspaceLabel }}
        </el-dropdown-item>
        <el-dropdown-item command="profile"><i class="el-icon-user" /> 修改资料</el-dropdown-item>
        <el-dropdown-item command="password"><i class="el-icon-lock" /> 修改密码</el-dropdown-item>
        <el-dropdown-item v-if="aiEnabled" command="aiToken"><i class="el-icon-key" /> Token 配置</el-dropdown-item>
        <el-dropdown-item divided command="logout"><i class="el-icon-switch-button" /> 退出登录</el-dropdown-item>
      </el-dropdown-menu>
    </el-dropdown>

    <el-dialog
      :visible.sync="profileVisible"
      title="修改资料"
      width="460px"
      custom-class="user-action-dialog"
      append-to-body>
      <el-form :model="profileForm" label-width="90px">
        <el-form-item label="头像">
          <div class="avatar-editor">
            <el-avatar :size="72" :src="profileForm.avatarUrl" icon="el-icon-user-solid" />
            <div>
              <el-button size="mini" icon="el-icon-upload2" @click="$refs.avatarInput.click()">上传头像</el-button>
              <el-button v-if="profileForm.avatarUrl" size="mini" @click="profileForm.avatarUrl = ''">恢复默认</el-button>
              <p class="avatar-tip">支持 JPG、PNG，建议不超过 1MB。</p>
              <input ref="avatarInput" class="hidden-file" type="file" accept="image/*" @change="chooseAvatar">
            </div>
          </div>
        </el-form-item>
        <el-form-item label="用户名"><el-input :value="currentUser.username" disabled /></el-form-item>
        <el-form-item label="姓名"><el-input v-model="profileForm.realName" placeholder="请输入姓名" /></el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="profileVisible=false">取消</el-button>
        <el-button type="primary" @click="saveProfile">保存</el-button>
      </span>
    </el-dialog>

    <el-dialog
      :visible.sync="passwordVisible"
      title="修改密码"
      width="420px"
      custom-class="user-action-dialog"
      append-to-body>
      <el-form :model="passwordForm" label-width="90px">
        <el-form-item label="原密码"><el-input v-model="passwordForm.oldPassword" type="password" show-password /></el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="passwordForm.newPassword" type="password" show-password />
          <p class="field-help">至少 12 位，并同时包含大写字母、小写字母、数字和特殊字符。</p>
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="passwordVisible=false">取消</el-button>
        <el-button type="primary" @click="changeMyPassword">保存</el-button>
      </span>
    </el-dialog>

    <el-dialog
      :visible.sync="tokenVisible"
      title="DeepSeek Token 配置"
      width="520px"
      custom-class="user-action-dialog token-config-dialog"
      append-to-body>
      <div class="token-provider">
        <div class="token-provider-icon"><i class="el-icon-cpu" /></div>
        <div>
          <strong>DeepSeek</strong>
          <p>当前仅支持 DeepSeek API Token。</p>
        </div>
        <el-tag v-if="tokenStatus.configured" type="success">已配置</el-tag>
        <el-tag v-else type="info">未配置</el-tag>
      </div>
      <el-alert
        v-if="!tokenStatus.personalMode"
        title="当前由系统提供 Token"
        description="管理员未要求使用个人 Token，你无需配置，AI 调用将使用系统额度。"
        type="info"
        :closable="false"
        show-icon />
      <template v-else>
        <el-form label-position="top">
          <el-form-item label="个人 DeepSeek Token">
            <el-input
              v-model.trim="tokenForm.apiKey"
              type="password"
              show-password
              autocomplete="new-password"
              placeholder="请输入 sk- 开头的 Token" />
            <p class="token-tip">保存后仅存储加密密文，页面不会再次显示原 Token。</p>
          </el-form-item>
        </el-form>
      </template>
      <div class="ai-disclaimer">
        <strong><i class="el-icon-warning-outline" /> AI 使用免责声明</strong>
        <p>{{ tokenStatus.disclaimer || defaultDisclaimer }}</p>
        <el-checkbox v-if="tokenStatus.personalMode" v-model="tokenForm.acceptedDisclaimer">我已阅读并同意以上说明</el-checkbox>
      </div>
      <span slot="footer">
        <el-button @click="tokenVisible=false">关闭</el-button>
        <el-button
          v-if="tokenStatus.personalMode && tokenStatus.configured"
          type="danger"
          plain
          @click="removeAiToken">清除 Token</el-button>
        <el-button
          v-if="tokenStatus.personalMode"
          type="primary"
          :loading="tokenSaving"
          @click="submitAiToken">加密保存</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { changePassword, clearAiToken, fetchAiTokenStatus, saveAiToken, updateProfile } from '../api'
import { firstAdminPath, firstStudentPath, hasAdminWorkspace, hasStudentWorkspace } from '../utils/workspace'

export default {
  data() {
    return {
      profileVisible: false,
      passwordVisible: false,
      tokenVisible: false,
      tokenSaving: false,
      tokenStatus: {},
      tokenForm: { apiKey: '', acceptedDisclaimer: false },
      defaultDisclaimer: 'AI 生成内容仅供学习参考，可能存在错误或遗漏。使用个人 Token 产生的费用由 DeepSeek 账户持有人承担，请勿提交敏感信息。',
      profileForm: { realName: '', avatarUrl: '' },
      passwordForm: { oldPassword: '', newPassword: '' }
    }
  },
  computed: {
    currentUser() {
      return this.$store.state.user || {}
    },
    displayName() {
      return this.currentUser.realName || this.currentUser.username || '用户'
    },
    avatarSrc() {
      return this.currentUser.avatarUrl || ''
    },
    aiEnabled() {
      return this.currentUser.aiEnabled === 1 || this.currentUser.aiEnabled === true
    },
    canSwitchWorkspace() {
      return hasAdminWorkspace(this.currentUser) && hasStudentWorkspace(this.currentUser)
    },
    isStudentWorkspace() {
      return this.$route.path.startsWith('/student')
    },
    workspaceLabel() {
      return this.isStudentWorkspace ? '进入管理端' : '返回用户端'
    },
    workspaceIcon() {
      return this.isStudentWorkspace ? 'el-icon-monitor' : 'el-icon-reading'
    }
  },
  created() {
    this.refreshAiStatus()
  },
  mounted() {
    this.$root.$on('open-ai-token-config', this.openAiToken)
  },
  beforeDestroy() {
    this.$root.$off('open-ai-token-config', this.openAiToken)
  },
  methods: {
    async refreshAiStatus() {
      try {
        const status = await fetchAiTokenStatus()
        this.$store.commit('updateUser', {
          aiEnabled: status.aiEnabled ? 1 : 0,
          aiUsePersonalToken: status.personalMode ? 1 : 0,
          aiTokenConfigured: !!status.configured
        })
      } catch (e) {
        // 保留登录态中的 AI 配置，用户主动操作时再显示具体错误。
      }
    },
    handleCommand(command) {
      if (command === 'workspace') this.switchWorkspace()
      if (command === 'profile') this.openProfile()
      if (command === 'password') this.openPassword()
      if (command === 'aiToken') this.openAiToken()
      if (command === 'logout') this.logout()
    },
    switchWorkspace() {
      const path = this.isStudentWorkspace
        ? firstAdminPath(this.currentUser)
        : firstStudentPath(this.currentUser)
      if (path && path !== this.$route.path) this.$router.push(path)
    },
    openProfile() {
      this.profileForm = {
        realName: this.currentUser.realName || '',
        avatarUrl: this.currentUser.avatarUrl || ''
      }
      this.profileVisible = true
    },
    openPassword() {
      this.passwordForm = { oldPassword: '', newPassword: '' }
      this.passwordVisible = true
    },
    async openAiToken() {
      this.tokenForm = { apiKey: '', acceptedDisclaimer: false }
      this.tokenStatus = await fetchAiTokenStatus()
      this.$store.commit('updateUser', {
        aiEnabled: this.tokenStatus.aiEnabled ? 1 : 0,
        aiUsePersonalToken: this.tokenStatus.personalMode ? 1 : 0,
        aiTokenConfigured: !!this.tokenStatus.configured
      })
      this.tokenVisible = true
    },
    async submitAiToken() {
      if (!this.tokenForm.apiKey) {
        this.$message.warning('请输入个人 DeepSeek Token')
        return
      }
      if (!this.tokenForm.acceptedDisclaimer) {
        this.$message.warning('请先阅读并同意免责声明')
        return
      }
      this.tokenSaving = true
      try {
        this.tokenStatus = await saveAiToken(this.tokenForm)
        this.$store.commit('updateUser', { aiTokenConfigured: true })
        this.tokenForm = { apiKey: '', acceptedDisclaimer: false }
        this.$message.success('个人 DeepSeek Token 已加密保存')
      } finally {
        this.tokenSaving = false
      }
    },
    async removeAiToken() {
      await this.$confirm('清除后，个人 Token 模式下将无法使用 AI 功能，确认继续？', '清除 Token')
      this.tokenStatus = await clearAiToken()
      this.$store.commit('updateUser', { aiTokenConfigured: false })
      this.tokenForm = { apiKey: '', acceptedDisclaimer: false }
      this.$message.success('个人 DeepSeek Token 已清除')
    },
    chooseAvatar(event) {
      const file = event.target.files[0]
      event.target.value = ''
      if (!file) return
      if (!file.type.startsWith('image/')) {
        this.$message.error('请选择图片文件')
        return
      }
      if (file.size > 1024 * 1024) {
        this.$message.error('头像图片不能超过 1MB')
        return
      }
      const reader = new FileReader()
      reader.onload = () => {
        this.profileForm.avatarUrl = reader.result
      }
      reader.readAsDataURL(file)
    },
    async saveProfile() {
      const result = await updateProfile(this.profileForm)
      this.$store.commit('setAuth', result)
      this.$message.success('资料已更新')
      this.profileVisible = false
    },
    async changeMyPassword() {
      await changePassword(this.passwordForm)
      this.$message.success('密码已修改，请重新登录')
      this.passwordVisible = false
      this.logout()
    },
    logout() {
      this.$store.commit('logout')
      this.$router.replace('/login')
    }
  }
}
</script>

<style scoped>
.user-trigger {
  align-items: center;
  background: #fff;
  border: 1px solid #dce6f0;
  border-radius: 999px;
  box-shadow: 0 8px 18px rgba(28, 43, 65, 0.06);
  color: #334155;
  cursor: pointer;
  display: flex;
  gap: 9px;
  min-height: 42px;
  padding: 4px 12px 4px 5px;
  transition: all 0.2s ease;
}
.user-trigger:hover {
  border-color: #b9ddd9;
  color: #1f8f8a;
  transform: translateY(-1px);
}
.user-name {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-dropdown /deep/ .el-dropdown-menu__item {
  min-width: 132px;
}
.avatar-editor {
  align-items: center;
  display: flex;
  gap: 16px;
}
.avatar-tip {
  color: #8a94a6;
  font-size: 12px;
  line-height: 1.5;
  margin: 8px 0 0;
}
.hidden-file {
  display: none;
}
.token-provider {
  align-items: center;
  background: #f7fbff;
  border: 1px solid #dce9f4;
  border-radius: 8px;
  display: flex;
  gap: 12px;
  margin-bottom: 18px;
  padding: 14px;
}
.token-provider > div:nth-child(2) {
  flex: 1;
}
.token-provider p,
.token-tip {
  color: #7b8798;
  font-size: 12px;
  margin: 4px 0 0;
}
.token-provider-icon {
  align-items: center;
  background: #e8f7f5;
  border-radius: 50%;
  color: #168f88;
  display: flex;
  font-size: 20px;
  height: 42px;
  justify-content: center;
  width: 42px;
}
.ai-disclaimer {
  background: #fff9eb;
  border: 1px solid #f2d797;
  border-radius: 8px;
  color: #66522f;
  padding: 14px;
}
.ai-disclaimer p {
  font-size: 13px;
  line-height: 1.7;
  margin: 8px 0 12px;
}
</style>

<style>
.user-action-dialog {
  background: #ffffff;
  border: 1px solid #dfe8f2;
  border-radius: 14px;
  box-shadow: 0 24px 70px rgba(28, 43, 65, 0.20);
}

.user-action-dialog .el-dialog__header,
.user-action-dialog .el-dialog__body,
.user-action-dialog .el-dialog__footer {
  background: #ffffff;
}
</style>
