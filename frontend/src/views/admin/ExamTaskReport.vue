<template>
  <div class="page" v-loading="loading">
    <div class="toolbar">
      <div><el-button icon="el-icon-back" @click="$router.push('/admin/exam-tasks')">返回任务</el-button><h2 class="page-title report-title">{{ task.name || '考试任务报表' }}</h2></div>
      <el-button type="primary" icon="el-icon-magic-stick" :loading="aiLoading" @click="generateAi">AI 分析报表</el-button>
    </div>
    <div class="metric-grid">
      <div v-for="item in metrics" :key="item.label" class="metric"><span>{{ item.label }}</span><strong>{{ item.value }}</strong><small>{{ item.note }}</small></div>
    </div>
    <div class="report-grid">
      <section class="report-panel">
        <h3>分数分布</h3>
        <div v-for="item in report.scoreDistribution || []" :key="item.label" class="bar-row"><span>{{ item.label }}</span><div><i :style="{width:barWidth(item.value, maxDistribution)}" /></div><strong>{{ item.value }} 人</strong></div>
      </section>
      <section class="report-panel">
        <h3>每日提交趋势</h3>
        <div v-if="(report.trend || []).length" class="trend-chart"><div v-for="item in report.trend || []" :key="item.date" class="trend-column"><i :style="{height:barWidth(item.count, maxTrend)}" /><strong>{{ item.count }}</strong><span>{{ String(item.date).slice(5) }}</span></div></div>
        <div v-else class="report-empty"><i class="el-icon-data-line" /><strong>暂无提交记录</strong><span>考生交卷后将在这里生成趋势</span></div>
      </section>
    </div>
    <section class="report-panel">
      <h3>知识点正确率</h3>
      <div v-if="(report.knowledgeStats || []).length" class="knowledge-grid"><div v-for="item in report.knowledgeStats || []" :key="item.name"><div><strong>{{ item.name }}</strong><span>{{ item.correct }}/{{ item.total }}</span></div><el-progress :percentage="Math.round(item.accuracy || 0)" :color="accuracyColor(item.accuracy)" /></div></div>
      <div v-else class="report-empty report-empty--wide"><i class="el-icon-pie-chart" /><strong>暂无知识点数据</strong><span>完成考试后将生成知识点分析</span></div>
    </section>
    <section v-if="report.aiReport" class="report-panel ai-report"><h3>AI 教学分析</h3><p>生成时间：{{ formatDateTime(report.aiReport.generatedAt) }}</p><div>{{ report.aiReport.content }}</div></section>
    <section class="report-panel">
      <h3>考生完成明细</h3>
      <el-table :data="report.users || []">
        <el-table-column prop="realName" label="姓名" min-width="130" /><el-table-column prop="username" label="账号" min-width="140" />
        <el-table-column prop="status" label="状态" width="110"><template slot-scope="{row}"><el-tag :type="row.status==='PASSED'?'success':row.status==='FAILED'?'danger':'info'">{{ statusText(row.status) }}</el-tag></template></el-table-column>
        <el-table-column prop="attemptsUsed" label="已考次数" width="100" /><el-table-column prop="bestScore" label="最好成绩" width="110" />
        <el-table-column label="完成时间" min-width="170"><template slot-scope="{row}">{{ formatDateTime(row.completedAt) }}</template></el-table-column>
      </el-table>
    </section>
  </div>
</template>

<script>
import { fetchExamTaskReport, generateExamTaskAiReport } from '../../api'
import { formatDateTime } from '../../utils/date'
export default {
  data: () => ({ loading: false, aiLoading: false, report: {}, task: {}, summary: {} }),
  computed: {
    maxDistribution() { return Math.max(1, ...(this.report.scoreDistribution || []).map(i => i.value)) },
    maxTrend() { return Math.max(1, ...(this.report.trend || []).map(i => i.count)) },
    metrics() {
      const s = this.summary
      return [
        { label:'分发人数', value:s.assigned || 0, note:'任务名单快照' }, { label:'参考率', value:`${s.participationRate || 0}%`, note:`${s.started || 0} 人已开始` },
        { label:'通过率', value:`${s.passRate || 0}%`, note:`${s.passed || 0} 人通过` }, { label:'平均分', value:s.averageScore || 0, note:`中位数 ${s.medianScore || 0}` },
        { label:'最高分', value:s.highestScore || 0, note:`最低分 ${s.lowestScore || 0}` }, { label:'平均用时', value:`${Math.round(s.averageDuration || 0)} 秒`, note:'按已交卷记录统计' }
      ]
    }
  },
  created() { this.load() },
  methods: {
    formatDateTime,
    async load() { this.loading = true; try { this.report = await fetchExamTaskReport(this.$route.params.id); this.task = this.report.task || {}; this.summary = this.report.summary || {} } finally { this.loading = false } },
    async generateAi() { this.aiLoading = true; try { await generateExamTaskAiReport(this.$route.params.id); await this.load(); this.$message.success('AI 报表分析已更新') } finally { this.aiLoading = false } },
    barWidth(value, max) { return `${Math.max(value ? 8 : 0, value * 100 / max)}%` },
    accuracyColor(value) { return value >= 80 ? '#35a66f' : value >= 60 ? '#d89b2b' : '#dc5a5a' },
    statusText(value) { return ({ASSIGNED:'待参加',IN_PROGRESS:'进行中',PASSED:'已通过',FAILED:'未通过',EXPIRED:'已过期'})[value] || value }
  }
}
</script>

<style scoped>
.report-title{display:inline-block;margin-left:14px}.metric-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin-bottom:16px}.metric,.report-panel{background:#fff;border:1px solid #e0e9f2;border-radius:8px}.metric{padding:18px}.metric span,.metric small{color:#7b8798;display:block}.metric strong{display:block;font-size:28px;margin:8px 0}.report-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.report-panel{margin-bottom:16px;padding:22px}.report-panel h3{margin:0 0 18px}.bar-row{align-items:center;display:grid;grid-template-columns:80px 1fr 60px;gap:12px;margin:14px 0}.bar-row>div{background:#edf2f7;border-radius:4px;height:12px;overflow:hidden}.bar-row i{background:#289f9a;display:block;height:100%}.trend-chart{align-items:end;display:flex;gap:16px;height:190px}.trend-column{align-items:center;display:flex;flex:1;flex-direction:column;height:100%;justify-content:flex-end;min-width:38px}.trend-column i{background:#4d9cf5;border-radius:4px 4px 0 0;min-height:4px;width:28px}.trend-column span{color:#7b8798;font-size:12px;margin-top:8px}.report-empty{align-items:center;background:#f8fafc;border:1px dashed #dbe5ef;border-radius:6px;color:#8a96a8;display:flex;flex-direction:column;height:188px;justify-content:center}.report-empty>i{color:#8ec4c1;font-size:38px;margin-bottom:12px}.report-empty>strong{color:#59677a;font-size:16px}.report-empty>span{font-size:13px;margin-top:7px}.report-empty--wide{height:150px}.knowledge-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 28px}.knowledge-grid>div>div{display:flex;justify-content:space-between}.ai-report{border-left:4px solid #209a95}.ai-report>div{line-height:1.9;white-space:pre-wrap}@media(max-width:1100px){.metric-grid{grid-template-columns:repeat(3,1fr)}}@media(max-width:760px){.metric-grid,.report-grid,.knowledge-grid{grid-template-columns:1fr}}
</style>
