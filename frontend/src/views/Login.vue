<template>
  <div class="login-page">
    <section class="intro">
      <div class="hero-badge">Smart Question Bank</div>
      <h1>智能题库</h1>
      <p>更简洁的题库管理和刷题体验。练习、考试、错题、推荐都围绕“下一步该练什么”展开。</p>
      <div class="chips">
        <el-tag>单选</el-tag>
        <el-tag type="success">多选</el-tag>
        <el-tag type="info">判断</el-tag>
      </div>
    </section>
    <el-card class="login-card" shadow="never">
      <h2 class="login-title">账号登录</h2>
      <p class="login-tip">账号由管理员统一创建，如需注册请联系管理员。</p>
      <el-form :model="form" label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            show-password
            @keyup.enter.native="submit"
          />
        </el-form-item>
        <div class="login-options">
          <el-checkbox v-model="rememberPassword">记住账号和密码</el-checkbox>
        </div>
        <el-button type="primary" class="full" @click="submit">登录</el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script>
import { login } from '../api'
import { defaultWorkspacePath } from '../utils/workspace'

const REMEMBER_LOGIN_KEY = 'questionBank.rememberLogin'

export default {
  data() {
    return {
      form: { username: '', password: '' },
      rememberPassword: false
    }
  },
  created() {
    this.loadRememberedLogin()
  },
  methods: {
    loadRememberedLogin() {
      try {
        const raw = localStorage.getItem(REMEMBER_LOGIN_KEY)
        if (!raw) return
        const remembered = JSON.parse(raw)
        this.form.username = remembered.username || ''
        this.form.password = remembered.password || ''
        this.rememberPassword = !!(this.form.username || this.form.password)
      } catch (error) {
        localStorage.removeItem(REMEMBER_LOGIN_KEY)
      }
    },
    saveRememberedLogin() {
      if (!this.rememberPassword) {
        localStorage.removeItem(REMEMBER_LOGIN_KEY)
        return
      }
      localStorage.setItem(REMEMBER_LOGIN_KEY, JSON.stringify({
        username: this.form.username,
        password: this.form.password
      }))
    },
    async submit() {
      const user = await login(this.form)
      this.saveRememberedLogin()
      this.$store.commit('setAuth', user)
      this.$router.replace(defaultWorkspacePath(user))
    }
  }
}
</script>

<style scoped>
.login-page {
  align-items: center;
  background:
    radial-gradient(circle at 18% 20%, rgba(22, 143, 138, 0.16), transparent 30%),
    radial-gradient(circle at 78% 10%, rgba(59, 130, 246, 0.14), transparent 26%),
    linear-gradient(135deg, #f8fbff 0%, #eef8f6 100%);
  display: grid;
  gap: 64px;
  grid-template-columns: minmax(0, 1fr) 420px;
  min-height: 100vh;
  overflow: hidden;
  padding: 8vw;
  position: relative;
}
.login-page::before {
  background: rgba(255, 255, 255, 0.58);
  border: 1px solid rgba(255, 255, 255, 0.78);
  border-radius: 28px;
  bottom: 8%;
  box-shadow: 0 28px 80px rgba(28, 43, 65, 0.08);
  content: "";
  height: 180px;
  left: 7%;
  position: absolute;
  transform: rotate(-3deg);
  width: 360px;
}
.intro {
  position: relative;
  z-index: 1;
}
.hero-badge {
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid #dce8f2;
  border-radius: 999px;
  color: #168f8a;
  display: inline-flex;
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.08em;
  margin-bottom: 20px;
  padding: 8px 14px;
  text-transform: uppercase;
}
.intro h1 {
  color: #122033;
  font-size: 58px;
  font-weight: 850;
  line-height: 1.08;
  margin: 0 0 20px;
}
.intro p {
  color: #667085;
  font-size: 20px;
  line-height: 1.8;
  max-width: 620px;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 26px;
}
.login-card {
  border: 1px solid rgba(220, 231, 242, 0.96);
  border-radius: 16px;
  box-shadow: 0 24px 70px rgba(28, 43, 65, 0.12);
  overflow: hidden;
  position: relative;
  z-index: 1;
}
.login-card /deep/ .el-card__body {
  padding: 32px;
}
.login-title {
  color: #1f2937;
  font-size: 25px;
  margin: 0 0 8px;
}
.login-tip {
  color: #667085;
  margin: 0 0 24px;
}
.login-options {
  align-items: center;
  display: flex;
  justify-content: space-between;
  margin: -4px 0 18px;
}
.login-options /deep/ .el-checkbox__label {
  color: #667085;
  font-weight: 700;
}
.full {
  width: 100%;
  height: 44px;
}
@media (max-width: 820px) {
  .login-page {
    grid-template-columns: 1fr;
  }
}
</style>
