<template>
  <div class="page">
    <div class="hero-panel">
      <div>
        <p class="eyebrow">Overview</p>
        <h2 class="page-title">数据看板</h2>
        <p class="muted">快速查看题库、试卷、用户和知识点的整体建设情况。</p>
      </div>
      <el-button v-if="isAdmin" icon="el-icon-download" @click="exportExcel">导出 Excel</el-button>
    </div>
    <div class="stat-grid">
      <div class="stat-card"><span class="muted">题目数量</span><strong>{{ summary.questionCount }}</strong></div>
      <div class="stat-card"><span class="muted">知识点</span><strong>{{ summary.knowledgePointCount }}</strong></div>
      <div class="stat-card"><span class="muted">试卷</span><strong>{{ summary.paperCount }}</strong></div>
      <div class="stat-card"><span class="muted">用户</span><strong>{{ summary.userCount }}</strong></div>
    </div>
    <div class="panel" style="margin-top:16px">
      <h3>管理建议</h3>
      <el-alert type="success" :closable="false" title="优先补齐题目解析，智能推荐会更容易帮助考生理解薄弱点。" />
    </div>
  </div>
</template>

<script>
import { exportAdminModule, fetchDashboardSummary } from '../../api'
import { downloadBlob } from '../../utils/download'

export default {
  data() {
    return {
      summary: {
        questionCount: 0,
        knowledgePointCount: 0,
        paperCount: 0,
        userCount: 0
      }
    }
  },
  computed: {
    isAdmin() {
      return this.$store.state.user && this.$store.state.user.roleCode === 'ADMIN'
    }
  },
  async created() {
    this.summary = await fetchDashboardSummary()
  },
  methods: {
    async exportExcel() {
      const response = await exportAdminModule('dashboard')
      downloadBlob(response, '数据看板.xlsx')
    }
  }
}
</script>

<style scoped>
.hero-panel {
  align-items: center;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.96), rgba(236, 249, 247, 0.96));
  border: 1px solid #dce8f2;
  border-radius: 14px;
  box-shadow: 0 14px 34px rgba(28, 43, 65, 0.08);
  display: flex;
  justify-content: space-between;
  margin-bottom: 18px;
  overflow: hidden;
  padding: 24px;
  position: relative;
}
.hero-panel::after {
  background: linear-gradient(135deg, rgba(22, 143, 138, 0.16), rgba(59, 130, 246, 0.10));
  border-radius: 999px;
  content: "";
  height: 160px;
  position: absolute;
  right: -44px;
  top: -74px;
  width: 160px;
}
.hero-panel > * {
  position: relative;
  z-index: 1;
}
.eyebrow {
  color: #168f8a;
  font-size: 12px;
  font-weight: 850;
  letter-spacing: 0.12em;
  margin: 0 0 8px;
  text-transform: uppercase;
}
</style>
