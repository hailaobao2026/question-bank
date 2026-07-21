<template>
  <div class="page">
    <div class="toolbar"><div><h2 class="page-title">我的考试任务</h2><p class="muted">查看待考、进行中和已完成的统一考试安排。</p></div><el-button icon="el-icon-refresh" @click="load">刷新</el-button></div>
    <div class="task-tabs"><el-radio-group v-model="filter"><el-radio-button label="ALL">全部</el-radio-button><el-radio-button label="TODO">待完成</el-radio-button><el-radio-button label="DONE">已完成</el-radio-button></el-radio-group></div>
    <div v-if="filtered.length" class="student-task-grid">
      <article v-for="item in filtered" :key="item.id" class="student-task-card" :class="{ unread:item.unread }">
        <div class="task-card-head"><div><el-tag size="mini" :type="statusTag(item.assignmentStatus)">{{ statusText(item.assignmentStatus) }}</el-tag><span v-if="item.unread" class="new-dot">新任务</span></div><strong>{{ scheduleText(item.scheduleType) }}</strong></div>
        <h3>{{ item.name }}</h3><p>{{ item.description || '请在规定时间内完成本次考试。' }}</p>
        <div class="task-meta"><span><i class="el-icon-document" />{{ item.paperName }}</span><span><i class="el-icon-time" />{{ timeText(item) }}</span><span><i class="el-icon-refresh" />剩余 {{ item.remainingAttempts }} 次</span><span><i class="el-icon-trophy" />{{ item.passScore == null ? '不限制及格分' : item.passScore + ' 分及格' }}</span></div>
        <div class="task-progress">
          <span>{{ item.resultPending ? '成绩状态' : '最好成绩' }}</span>
          <strong>{{ item.resultPending ? '截止后公布' : `${item.bestScore || 0} 分` }}</strong>
        </div>
        <div class="task-actions">
          <el-button v-if="(item.records || []).length" @click="showRecords(item)">历次成绩</el-button>
          <el-button type="primary" :disabled="!item.available" @click="start(item)">{{ item.assignmentStatus === 'IN_PROGRESS' ? '继续考试' : item.available ? '开始考试' : disabledText(item) }}</el-button>
        </div>
      </article>
    </div>
    <el-empty v-else description="暂无考试任务" />
    <el-dialog :visible.sync="recordVisible" :title="`${recordTask.name || '考试任务'} - 历次成绩`" width="760px">
      <el-table :data="recordTask.records || []">
        <el-table-column prop="attemptNo" label="次数" width="80" />
        <el-table-column label="得分"><template slot-scope="{row}"><strong>{{ recordTask.resultPending ? '待公布' : `${row.score} / ${row.totalScore}` }}</strong></template></el-table-column>
        <el-table-column label="用时"><template slot-scope="{row}">{{ durationText(row.durationSeconds) }}</template></el-table-column>
        <el-table-column label="提交时间" min-width="170"><template slot-scope="{row}">{{ formatDateTime(row.submitTime) }}</template></el-table-column>
        <el-table-column label="方式" width="100"><template slot-scope="{row}"><el-tag size="mini" :type="row.forcedSubmit ? 'warning' : 'success'">{{ row.forcedSubmit ? '自动交卷' : '主动交卷' }}</el-tag></template></el-table-column>
        <el-table-column label="操作" width="80"><template slot-scope="{row}"><el-button type="text" :disabled="recordTask.resultPending" @click="review(row)">复习</el-button></template></el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script>
import { fetchMyExamTasks } from '../../api'
import { formatDateTime } from '../../utils/date'
export default {
  data: () => ({ list: [], filter: 'ALL', recordVisible: false, recordTask: {} }),
  computed: {
    filtered() { if (this.filter === 'TODO') return this.list.filter(i => !['PASSED','FAILED','EXPIRED'].includes(i.assignmentStatus)); if (this.filter === 'DONE') return this.list.filter(i => ['PASSED','FAILED','EXPIRED'].includes(i.assignmentStatus)); return this.list }
  },
  created() { this.load() },
  methods: {
    async load() { this.list = await fetchMyExamTasks(true) },
    start(item) { this.$router.push({ path:'/student/exam', query:{ taskId:item.id } }) },
    showRecords(item) { this.recordTask = item; this.recordVisible = true },
    review(row) { this.$router.push({ path:'/student/exam', query:{ taskId:this.recordTask.id, reviewId:row.id } }) },
    formatDateTime,
    durationText(value) { const seconds = Number(value || 0); return `${Math.floor(seconds / 60)}分${seconds % 60}秒` },
    statusText(v) { return ({ASSIGNED:'待参加',IN_PROGRESS:'进行中',SUBMITTED:'已提交',PASSED:'已通过',FAILED:'未通过',EXPIRED:'已过期'})[v] || v },
    statusTag(v) { return v === 'PASSED' ? 'success' : v === 'FAILED' ? 'danger' : v === 'IN_PROGRESS' ? 'warning' : 'info' },
    scheduleText(v) { return ({FIXED:'定时考试',WINDOW:'区间考试',DEADLINE:'截止前完成',PERMANENT:'长期有效'})[v] || v },
    timeText(item) { if (item.scheduleType === 'PERMANENT') return '长期有效'; if (item.scheduleType === 'DEADLINE') return `截止 ${formatDateTime(item.endTime)}`; return `${formatDateTime(item.startTime)} 至 ${formatDateTime(item.endTime)}` },
    disabledText(item) { if (item.assignmentStatus === 'PASSED') return '已通过'; if (!item.remainingAttempts) return '次数已用完'; return '当前不可参加' }
  }
}
</script>

<style scoped>
.task-tabs{margin-bottom:18px}.student-task-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.student-task-card{background:#fff;border:1px solid #dde7f0;border-radius:8px;padding:22px;position:relative}.student-task-card.unread{border-left:4px solid #1f9a95}.task-card-head,.task-progress{align-items:center;display:flex;justify-content:space-between}.task-card-head>strong{color:#758296;font-size:13px}.new-dot{color:#e76a52;font-size:12px;margin-left:8px}.student-task-card h3{font-size:20px;margin:18px 0 8px}.student-task-card>p{color:#748095;min-height:42px}.task-meta{display:grid;grid-template-columns:1fr 1fr;gap:10px;background:#f7fafc;margin:16px 0;padding:14px}.task-meta span{color:#5c6879;font-size:13px}.task-meta i{color:#209a95;margin-right:6px}.task-progress{border-top:1px solid #edf1f5;margin:16px 0;padding-top:14px}.task-actions{display:flex;justify-content:flex-end}@media(max-width:800px){.student-task-grid{grid-template-columns:1fr}.task-meta{grid-template-columns:1fr}}
</style>
