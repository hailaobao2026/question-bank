<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">考试任务</h2>
        <p class="muted">向指定用户分发试卷，统一控制时间、次数、及格规则并跟踪完成情况。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="openCreate">新建考试任务</el-button>
    </div>

    <el-form class="filter-panel filter-panel--single-line" :inline="true">
      <el-form-item label="任务名称"><el-input v-model="filters.name" clearable placeholder="输入任务名称" @input="resetPage" /></el-form-item>
      <el-form-item label="状态">
        <el-select v-model="filters.status" clearable placeholder="全部状态" @change="resetPage">
          <el-option label="草稿" :value="0" /><el-option label="已发布" :value="1" /><el-option label="已结束" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item><el-button @click="resetFilters">重置</el-button></el-form-item>
    </el-form>

    <el-table class="panel" :data="list">
      <el-table-column prop="name" label="任务名称" min-width="220" show-overflow-tooltip />
      <el-table-column prop="paperName" label="试卷" min-width="180" show-overflow-tooltip />
      <el-table-column label="时间规则" min-width="180">
        <template slot-scope="{ row }">
          <strong>{{ scheduleText(row.scheduleType) }}</strong>
          <small class="table-sub">{{ scheduleRange(row) }}</small>
        </template>
      </el-table-column>
      <el-table-column label="完成情况" width="150">
        <template slot-scope="{ row }">{{ row.completedCount || 0 }} / {{ row.assignedCount || 0 }} 人</template>
      </el-table-column>
      <el-table-column label="次数/及格" width="150">
        <template slot-scope="{ row }">{{ row.maxAttempts }} 次 / {{ row.passScore == null ? '不限制' : row.passScore + ' 分' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template slot-scope="{ row }"><el-tag :type="statusTag(row.status)">{{ statusText(row.status) }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="250" fixed="right">
        <template slot-scope="{ row }">
          <el-button v-if="row.status === 0" type="text" @click="openEdit(row)">编辑</el-button>
          <el-button v-if="row.status === 0" type="text" @click="publish(row)">发布</el-button>
          <el-button v-if="row.status !== 0" type="text" @click="$router.push(`/admin/exam-tasks/${row.id}/report`)">报表</el-button>
          <el-button v-if="row.status === 1" type="text" @click="close(row)">结束</el-button>
          <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination class="table-pagination" background layout="total, sizes, prev, pager, next" :total="total"
      :current-page.sync="page.current" :page-size.sync="page.size" :page-sizes="[10,20,50]"
      @current-change="loadTasks" @size-change="resetPage" />

    <el-dialog :visible.sync="visible" :title="form.id ? '编辑考试任务' : '新建考试任务'" width="920px" top="4vh">
      <el-steps :active="step" finish-status="success" simple>
        <el-step title="任务与试卷" /><el-step title="选择考生" /><el-step title="考试规则" /><el-step title="确认发布" />
      </el-steps>
      <el-form ref="formRef" class="task-form" :model="form" :rules="rules" label-width="110px">
        <section v-show="step===0">
          <el-form-item label="任务名称" prop="name"><el-input v-model="form.name" maxlength="128" show-word-limit /></el-form-item>
          <el-form-item label="选择试卷" prop="paperId">
            <el-select v-model="form.paperId" filterable placeholder="请选择已启用试卷" style="width:100%" @change="loadCandidates">
              <el-option v-for="paper in enabledPapers" :key="paper.id" :label="paper.name" :value="paper.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="任务说明"><el-input v-model="form.description" type="textarea" :rows="4" maxlength="500" show-word-limit /></el-form-item>
        </section>
        <section v-show="step===1">
          <el-alert type="info" :closable="false" title="发布时会保存考生名单快照，之后新增用户不会自动加入本次考试。" />
          <el-transfer v-model="form.userIds" class="user-transfer" filterable filter-placeholder="搜索姓名或账号"
            :titles="['可选用户','已分配用户']" :data="candidateData" />
        </section>
        <section v-show="step===2">
          <el-form-item label="时间规则" prop="scheduleType">
            <el-radio-group v-model="form.scheduleType" @change="handleScheduleTypeChange">
              <el-radio-button label="FIXED">定时开始</el-radio-button>
              <el-radio-button label="WINDOW">指定区间</el-radio-button>
              <el-radio-button label="DEADLINE">仅限截止</el-radio-button>
              <el-radio-button label="PERMANENT">长期有效</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item v-if="['FIXED','WINDOW'].includes(form.scheduleType)" label="开始时间" prop="startTime">
            <el-date-picker v-model="form.startTime" class="task-date-picker" type="datetime"
              format="yyyy-MM-dd HH:mm:ss" value-format="yyyy-MM-dd[T]HH:mm:ss"
              popper-class="exam-task-date-popper" default-time="09:00:00" placeholder="选择开始时间" />
          </el-form-item>
          <el-form-item v-if="['WINDOW','DEADLINE'].includes(form.scheduleType)" label="截止时间" prop="endTime">
            <el-date-picker v-model="form.endTime" class="task-date-picker" type="datetime"
              format="yyyy-MM-dd HH:mm:ss" value-format="yyyy-MM-dd[T]HH:mm:ss"
              popper-class="exam-task-date-popper" default-time="23:59:59" placeholder="选择截止时间" />
          </el-form-item>
          <el-form-item label="最多考试次数"><el-input-number v-model="form.maxAttempts" :min="1" :max="100" /></el-form-item>
          <el-form-item label="及格分数">
            <el-input-number v-model="form.passScore" :min="0" :step="0.5" placeholder="不填写则不限制" />
            <span class="form-help">留空表示只统计完成，不判断通过。</span>
          </el-form-item>
          <el-form-item label="通过后停考"><el-switch v-model="form.stopAfterPass" :active-value="1" :inactive-value="0" /></el-form-item>
          <el-form-item label="成绩发布">
            <el-radio-group v-model="form.resultPublishType"><el-radio label="IMMEDIATE">交卷后立即查看</el-radio><el-radio label="AFTER_END">截止后查看</el-radio></el-radio-group>
          </el-form-item>
          <el-form-item label="站内提醒"><el-switch v-model="form.notifyEnabled" :active-value="1" :inactive-value="0" /></el-form-item>
        </section>
        <section v-show="step===3" class="confirm-grid">
          <div><span>任务</span><strong>{{ form.name }}</strong></div>
          <div><span>试卷</span><strong>{{ paperName(form.paperId) }}</strong></div>
          <div><span>考生人数</span><strong>{{ form.userIds.length }} 人</strong></div>
          <div><span>时间规则</span><strong>{{ scheduleText(form.scheduleType) }}</strong></div>
          <div><span>考试次数</span><strong>{{ form.maxAttempts }} 次</strong></div>
          <div><span>通过标准</span><strong>{{ form.passScore == null ? '不限制' : form.passScore + ' 分' }}</strong></div>
          <el-alert type="warning" :closable="false" title="保存后任务仍是草稿；点击列表中的“发布”才会生成不可变试卷快照并通知考生。" />
        </section>
      </el-form>
      <span slot="footer">
        <el-button v-if="step>0" @click="step--">上一步</el-button>
        <el-button @click="visible=false">取消</el-button>
        <el-button v-if="step<3" type="primary" @click="nextStep">下一步</el-button>
        <el-button v-else type="primary" :loading="saving" @click="save">保存草稿</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { closeExamTask, deleteExamTask, fetchAdminExamTask, fetchAdminExamTasks, fetchExamTaskCandidates, fetchPapers, publishExamTask, saveExamTask } from '../../api'
import { asList, asPage } from '../../utils/list'
import { formatDateTime } from '../../utils/date'

const blank = () => ({ id: null, name: '', paperId: '', description: '', scheduleType: 'PERMANENT', startTime: null, endTime: null, maxAttempts: 1, passScore: null, stopAfterPass: 1, resultPublishType: 'IMMEDIATE', notifyEnabled: 1, userIds: [] })
export default {
  data() {
    return {
      list: [], papers: [], candidates: [], total: 0, visible: false, step: 0, saving: false, form: blank(),
      filters: { name: '', status: '' }, page: { current: 1, size: 10 },
      rules: { name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }], paperId: [{ required: true, message: '请选择试卷', trigger: 'change' }] }
    }
  },
  computed: {
    enabledPapers() { return this.papers.filter(item => item.status === 1) },
    candidateData() { return this.candidates.map(item => ({ key: item.id, label: `${item.realName || item.username}（${item.username}）` })) }
  },
  created() { this.load() },
  methods: {
    async load() { await Promise.all([this.loadTasks(), this.loadPapers()]) },
    async loadTasks() {
      const result = asPage(await fetchAdminExamTasks({ ...this.filters, current: this.page.current, size: this.page.size }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
    },
    async loadPapers() { this.papers = asList(await fetchPapers()) },
    resetPage() { this.page.current = 1; this.loadTasks() },
    resetFilters() { this.filters = { name: '', status: '' }; this.resetPage() },
    openCreate() { this.form = blank(); this.step = 0; this.candidates = []; this.visible = true },
    async openEdit(row) { this.form = { ...blank(), ...(await fetchAdminExamTask(row.id)) }; this.step = 0; this.visible = true; await this.loadCandidates(this.form.paperId) },
    async loadCandidates(paperId) { this.candidates = paperId ? await fetchExamTaskCandidates(paperId) : []; this.form.userIds = this.form.userIds.filter(id => this.candidates.some(item => item.id === id)) },
    handleScheduleTypeChange(type) {
      if (type === 'FIXED') this.form.endTime = null
      if (type === 'DEADLINE') this.form.startTime = null
      if (type === 'PERMANENT') {
        this.form.startTime = null
        this.form.endTime = null
      }
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate(['startTime', 'endTime']))
    },
    nextStep() {
      if (this.step === 0) return this.$refs.formRef.validate(valid => { if (valid) this.step++ })
      if (this.step === 1 && !this.form.userIds.length) return this.$message.warning('请至少选择一名考生')
      this.step++
    },
    async save() { this.saving = true; try { await saveExamTask(this.form); this.visible = false; await this.load(); this.$message.success('考试任务草稿已保存') } finally { this.saving = false } },
    async publish(row) { await this.$confirm('发布后将冻结本次考试的题目、答案和分值快照，确认发布吗？', '发布确认'); await publishExamTask(row.id); await this.load(); this.$message.success('任务已发布') },
    async close(row) { await this.$confirm('结束后考生将不能再开始考试，确认结束吗？', '结束确认'); await closeExamTask(row.id); await this.load() },
    async remove(row) {
      const hasRecords = (row.completedCount || 0) > 0
      const message = row.status === 0
        ? '确认删除该考试任务草稿吗？'
        : hasRecords
          ? '该任务已有考试记录，删除后任务、成绩和答题明细都无法恢复，确认继续吗？'
          : '删除后考生将无法再查看或参加该任务，确认继续吗？'
      await this.$confirm(message, '删除考试任务', { type: 'warning', confirmButtonText: '确认删除' })
      await deleteExamTask(row.id)
      await this.load()
      this.$message.success('考试任务已删除')
    },
    paperName(id) { const item = this.papers.find(p => p.id === id); return item ? item.name : '-' },
    scheduleText(type) { return ({ FIXED: '定时开始', WINDOW: '指定区间', DEADLINE: '截止前完成', PERMANENT: '长期有效' })[type] || type },
    scheduleRange(row) { if (row.scheduleType === 'PERMANENT') return '不限制开始和截止'; if (row.scheduleType === 'DEADLINE') return `截止 ${formatDateTime(row.endTime)}`; return `${formatDateTime(row.startTime)} 至 ${formatDateTime(row.endTime)}` },
    statusText(status) { return ['草稿','已发布','已结束'][status] || '未知' },
    statusTag(status) { return status === 1 ? 'success' : status === 2 ? 'info' : 'warning' }
  }
}
</script>

<style scoped>
.table-sub{display:block;color:#8a96a8;margin-top:4px}.task-form{padding-top:24px}.task-date-picker{width:360px}.user-transfer{display:flex;justify-content:center;margin-top:18px}.user-transfer /deep/ .el-transfer-panel{width:330px}.confirm-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;padding:24px 10px}.confirm-grid>div{background:#f7fafc;border:1px solid #e3ebf3;border-radius:6px;padding:16px}.confirm-grid span{color:#7a8798;display:block;margin-bottom:8px}.confirm-grid .el-alert{grid-column:1/-1}.form-help{color:#8a96a8;margin-left:12px}@media(max-width:800px){.task-date-picker{width:100%}.confirm-grid{grid-template-columns:1fr}.user-transfer{display:block;overflow:auto}}
</style>

<style>
/* 日期面板挂载在 body，必须高于考试任务弹窗及其遮罩才能接收点击。 */
.exam-task-date-popper {
  z-index: 10000 !important;
}
</style>
