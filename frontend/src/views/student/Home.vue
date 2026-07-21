<template>
  <div class="page">
    <section class="study-hero">
      <div>
        <p class="eyebrow">Today</p>
        <h2 class="page-title">学习首页</h2>
        <p class="muted">从推荐、错题和最近练习里找到下一步该做的题。</p>
      </div>
      <el-button type="primary" @click="$router.push('/student/exam')">开始模拟考试</el-button>
    </section>
    <div class="stat-grid">
      <div class="stat-card"><span class="muted">累计答题</span><strong>{{ overview.answerCount || 0 }}</strong></div>
      <div class="stat-card"><span class="muted">正确率</span><strong>{{ overview.accuracy || 0 }}%</strong></div>
      <div class="stat-card"><span class="muted">待掌握错题</span><strong>{{ overview.wrongCount || 0 }}</strong></div>
      <div class="stat-card"><span class="muted">今日建议</span><strong>10 题</strong></div>
    </div>
    <div class="panel" style="margin-top:16px">
      <h3>下一步建议</h3>
      <p class="muted">{{ recommendation.reason || '完成几道练习后，系统会根据错题推荐更合适的题目。' }}</p>
      <el-button type="primary" @click="$router.push('/student/recommendation')">查看智能推荐</el-button>
      <el-button @click="$router.push('/student/practice')">开始章节练习</el-button>
    </div>
    <div class="panel notice-panel">
      <div class="panel-head">
        <h3>热点公告</h3>
        <el-button type="text" @click="$router.push('/student/notices')">查看更多</el-button>
      </div>
      <button v-for="item in notices" :key="item.id" class="notice-item" @click="$router.push(`/student/notices/${item.id}`)">
        <span>{{ item.title }}</span>
        <el-tag v-if="item.recommended === 1" size="mini" type="danger">推荐</el-tag>
      </button>
      <el-empty v-if="!notices.length" description="暂无公告" />
    </div>
  </div>
</template>

<script>
import { fetchNotices, fetchRecommendation, fetchStudentOverview } from '../../api'

export default {
  data() { return { overview: {}, recommendation: {}, notices: [] } },
  computed: {
    currentBankId() { return this.$store.state.currentBankId }
  },
  async created() {
    this.load()
  },
  watch: {
    currentBankId() { this.loadRecommendation() }
  },
  methods: {
    async load() {
      this.overview = await fetchStudentOverview()
      this.notices = (await fetchNotices()).slice(0, 5)
      await this.loadRecommendation()
    },
    async loadRecommendation() {
      if (!this.currentBankId) {
        this.recommendation = { reason: '请先开通并切换题库。' }
        return
      }
      this.recommendation = await fetchRecommendation({ bankId: this.currentBankId })
    }
  }
}
</script>

<style scoped>
.study-hero {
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
.study-hero::after {
  background: linear-gradient(135deg, rgba(22, 143, 138, 0.16), rgba(59, 130, 246, 0.10));
  border-radius: 999px;
  content: "";
  height: 160px;
  position: absolute;
  right: -44px;
  top: -74px;
  width: 160px;
}
.study-hero > * {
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
.notice-panel {
  margin-top: 16px;
}
.panel-head {
  align-items: center;
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}
.panel-head h3 {
  margin: 0;
}
.notice-item {
  align-items: center;
  background: transparent;
  border: 0;
  border-top: 1px solid #edf2f7;
  color: #ff555a;
  cursor: pointer;
  display: flex;
  font-size: 15px;
  font-weight: 750;
  gap: 10px;
  justify-content: flex-start;
  padding: 13px 0;
  text-align: left;
  width: 100%;
}
.notice-item:hover {
  color: #168f8a;
}
</style>
