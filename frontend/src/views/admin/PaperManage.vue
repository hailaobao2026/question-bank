<template>
  <div class="page">
    <div class="toolbar">
      <h2 class="page-title">试卷管理</h2>
      <div class="toolbar-actions">
        <el-button v-if="isAdmin" icon="el-icon-download" @click="exportExcel">导出 Excel</el-button>
        <el-button icon="el-icon-magic-stick" :disabled="!aiEnabled || !manageableBanks.length" @click="openAiGenerate">AI 组卷</el-button>
        <el-button type="primary" icon="el-icon-plus" :disabled="!manageableBanks.length" @click="open()">新增试卷</el-button>
      </div>
    </div>
    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="试卷名称">
        <el-input v-model="filters.name" clearable placeholder="输入试卷名称" @input="resetPage" />
      </el-form-item>
      <el-form-item label="题库">
        <el-select v-model="filters.bankId" filterable clearable placeholder="全部题库" @change="resetPage">
          <el-option v-for="bank in banks" :key="bank.id" :value="bank.id" :label="bank.name" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="filters.status" clearable placeholder="全部状态" @change="resetPage">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table class="panel" :data="list">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column label="题库" min-width="160" show-overflow-tooltip>
        <template slot-scope="{ row }">{{ bankName(row.bankId) }}</template>
      </el-table-column>
      <el-table-column prop="name" label="试卷名称" min-width="260" show-overflow-tooltip />
      <el-table-column prop="durationMinutes" label="时长/分钟" width="105" />
      <el-table-column prop="totalScore" label="总分" width="80" />
      <el-table-column label="题目数" width="90">
        <template slot-scope="{ row }">{{ paperQuestionCount(row) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="190">
        <template slot-scope="{ row }">
          <template v-if="canManageBank(row.bankId)">
            <el-button type="text" @click="open(row)">编辑</el-button>
            <el-button type="text" @click="toggleStatus(row)">{{ row.status === 1 ? '停用' : '启用' }}</el-button>
            <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
          </template>
          <el-tag v-else size="mini" type="info">只读</el-tag>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      class="table-pagination"
      background
      layout="total, sizes, prev, pager, next, jumper"
      :total="total"
      :current-page.sync="page.current"
      :page-size.sync="page.size"
      :page-sizes="[10, 20, 50]"
      @current-change="load"
      @size-change="resetPage"
    />
    <el-dialog :visible.sync="visible" title="试卷" width="1180px" class="paper-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="题库" prop="bankId"><el-select v-model="form.bankId" @change="syncPaperQuestionsByBank"><el-option v-for="bank in manageableBanks" :key="bank.id" :value="bank.id" :label="bank.name" /></el-select></el-form-item>
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" placeholder="请输入试卷名称" /></el-form-item>
        <el-form-item label="时长" prop="durationMinutes"><el-input-number v-model="form.durationMinutes" :min="1" /></el-form-item>
        <el-form-item label="总分">
          <div class="score-summary-line">
            <strong>{{ scoreText(selectedQuestionTotalScore) }}</strong>
            <span>根据已选题目分值自动计算</span>
          </div>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="启用" inactive-text="停用" />
        </el-form-item>
        <el-form-item label="选择题目" class="question-transfer-form-item">
          <el-transfer
            v-model="form.questionIds"
            class="question-transfer"
            filterable
            :filter-method="filterQuestion"
            filter-placeholder="输入题干、知识点、题型或难度"
            :titles="['题库题目', '试卷题目']"
            :button-texts="['移除', '加入']"
            :data="questionTransferData"
          />
        </el-form-item>
      </el-form>
      <span slot="footer"><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></span>
    </el-dialog>
    <el-dialog :visible.sync="aiVisible" title="AI 组卷" width="640px">
      <el-alert
        type="info"
        :closable="false"
        title="AI 负责理解组卷需求，最终试卷仍从已有题库中抽题。题库数量不足时会自动放宽条件补题。"
      />
      <el-form ref="aiFormRef" class="ai-paper-form" :model="aiForm" :rules="aiRules" label-width="90px">
        <el-form-item label="组卷需求" prop="requirement">
          <el-input
            v-model="aiForm.requirement"
            type="textarea"
            :rows="4"
            maxlength="200"
            show-word-limit
            placeholder="例如：组一套 Java 集合相关的多选题，20 道，中等难度"
          />
        </el-form-item>
        <el-form-item label="题库" prop="bankId">
          <el-select v-model="aiForm.bankId" placeholder="请选择题库" style="width:100%">
            <el-option v-for="bank in manageableBanks" :key="bank.id" :value="bank.id" :label="bank.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="题目数量" prop="count">
          <el-input-number v-model="aiForm.count" :min="1" :max="100" />
        </el-form-item>
        <el-form-item label="题型">
          <el-select v-model="aiForm.type" clearable placeholder="不限题型" style="width:100%">
            <el-option label="单选题" value="SINGLE" />
            <el-option label="多选题" value="MULTIPLE" />
            <el-option label="判断题" value="JUDGE" />
            <el-option label="填空题" value="FILL" />
            <el-option label="计算题" value="CALCULATION" />
            <el-option label="作图题" value="DRAWING" />
          </el-select>
        </el-form-item>
        <el-form-item label="知识点">
          <el-select v-model="aiForm.knowledgePointId" clearable placeholder="不限知识点" style="width:100%">
            <el-option v-for="item in knowledgePoints" :key="item.id" :value="item.id" :label="item.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="难度">
          <el-select v-model="aiForm.difficulty" clearable placeholder="不限难度" style="width:100%">
            <el-option label="简单" value="EASY" />
            <el-option label="中等" value="MEDIUM" />
            <el-option label="困难" value="HARD" />
          </el-select>
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="aiVisible=false">取消</el-button>
        <el-button type="primary" :loading="aiGenerating" @click="generatePaperByAi">生成试卷</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { deletePaper, exportAdminModule, fetchKnowledgePoints, fetchPapers, fetchQuestionBanks, fetchQuestions, generateAiPaper, savePaper } from '../../api'
import { asList, asPage } from '../../utils/list'
import { ensureAiReady } from '../../utils/aiAccess'
import { downloadBlob } from '../../utils/download'
import { difficultyText, questionTypeText } from '../../utils/dicts'

export default {
  data() {
    return {
      list: [],
      total: 0,
      questions: [],
      banks: [],
      knowledgePoints: [],
      visible: false,
      aiVisible: false,
      aiGenerating: false,
      form: {},
      aiForm: { requirement: '', count: 10, bankId: '', type: '', knowledgePointId: '', difficulty: '' },
      aiRules: {
        requirement: [
          { required: true, message: '请输入组卷需求', trigger: 'blur' },
          { min: 4, max: 200, message: '组卷需求为 4-200 个字符', trigger: 'blur' }
        ],
        count: [
          { required: true, message: '请输入题目数量', trigger: 'change' },
          { type: 'number', min: 1, max: 100, message: '题目数量必须在 1-100 之间', trigger: 'change' }
        ],
        bankId: [
          { required: true, message: '请选择题库', trigger: 'change' }
        ]
      },
      rules: {
        bankId: [
          { required: true, message: '请选择题库', trigger: 'change' }
        ],
        name: [
          { required: true, message: '请输入试卷名称', trigger: 'blur' },
          { min: 1, max: 100, message: '试卷名称不能超过 100 个字符', trigger: 'blur' }
        ],
        durationMinutes: [
          { required: true, message: '请输入考试时长', trigger: 'change' }
        ]
      },
      filters: { name: '', bankId: '', status: '' },
      page: { current: 1, size: 10 }
    }
  },
  computed: {
    isAdmin() {
      return this.$store.state.user && this.$store.state.user.roleCode === 'ADMIN'
    },
    aiEnabled() {
      const user = this.$store.state.user || {}
      return user.aiEnabled === 1 || user.aiEnabled === true
    },
    manageableBanks() {
      return this.banks.filter(bank => this.isAdmin || bank.manageable)
    },
    questionTransferData() {
      return this.questions.filter(question => !this.form.bankId || question.bankId === this.form.bankId).map(question => {
        const title = this.plainText(question.title)
        const knowledgePoint = this.knowledgePointName(question.knowledgePointId)
        const type = questionTypeText(question.type)
        const difficulty = difficultyText(question.difficulty)
        const score = this.scoreText(question.score)
        return {
          key: question.id,
          label: `${title}（${knowledgePoint} / ${type} / ${difficulty} / ${score}分）`,
          searchText: `${title} ${knowledgePoint} ${type} ${difficulty} ${score}`
        }
      })
    },
    selectedQuestionTotalScore() {
      const selectedIds = this.form.questionIds || []
      return selectedIds.reduce((total, id) => {
        const question = this.questions.find(item => item.id === id)
        return total + this.questionScore(question && question.score)
      }, 0)
    }
  },
  async created() {
    await Promise.all([this.load(), this.loadQuestionOptions()])
  },
  methods: {
    async load() {
      const result = asPage(await fetchPapers({ ...this.filters, current: this.page.current, size: this.page.size }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
    },
    async loadQuestionOptions() {
      const [questions, knowledgePoints, banks] = await Promise.all([fetchQuestions({}), fetchKnowledgePoints(), fetchQuestionBanks()])
      this.questions = asList(questions)
      this.knowledgePoints = asList(knowledgePoints)
      this.banks = asList(banks)
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { name: '', bankId: '', status: '' }
      this.resetPage()
    },
    open(row = {}) {
      const filteredBank = this.manageableBanks.find(bank => bank.id === this.filters.bankId)
      this.form = {
        durationMinutes: 45,
        totalScore: 0,
        status: 1,
        bankId: (filteredBank && filteredBank.id) || (this.manageableBanks[0] && this.manageableBanks[0].id),
        ...row,
        questionIds: row.questionIds ? [...row.questionIds] : []
      }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    async openAiGenerate() {
      if (!await ensureAiReady(this)) return
      const filteredBank = this.manageableBanks.find(bank => bank.id === this.filters.bankId)
      this.aiForm = { requirement: '', count: 10, bankId: (filteredBank && filteredBank.id) || (this.manageableBanks[0] && this.manageableBanks[0].id) || '', type: '', knowledgePointId: '', difficulty: '' }
      this.aiVisible = true
      this.$nextTick(() => this.$refs.aiFormRef && this.$refs.aiFormRef.clearValidate())
    },
    async generatePaperByAi() {
      await this.$refs.aiFormRef.validate()
      if (!await ensureAiReady(this)) return
      this.aiGenerating = true
      try {
        const paper = await generateAiPaper({
          requirement: this.aiForm.requirement.trim(),
          count: this.aiForm.count,
          bankId: this.aiForm.bankId,
          type: this.aiForm.type || null,
          knowledgePointId: this.aiForm.knowledgePointId || null,
          difficulty: this.aiForm.difficulty || null
        })
        this.aiVisible = false
        await this.load()
        this.$message.success(`AI 已生成试卷「${paper.name}」`)
      } finally {
        this.aiGenerating = false
      }
    },
    async save() {
      await this.$refs.formRef.validate()
      if (!this.form.name || !this.form.name.trim()) {
        this.$message.warning('请输入试卷名称')
        return
      }
      this.form.name = this.form.name.trim()
      await savePaper({ ...this.form, totalScore: this.selectedQuestionTotalScore })
      this.visible = false
      this.load()
    },
    async toggleStatus(row) {
      const nextStatus = row.status === 1 ? 0 : 1
      await savePaper({ ...row, status: nextStatus })
      this.$message.success(nextStatus === 1 ? '试卷已启用' : '试卷已停用')
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除试卷「${row.name}」？`, '删除确认')
      await deletePaper(row.id)
      this.$message.success('试卷已删除')
      this.load()
    },
    async exportExcel() {
      const response = await exportAdminModule('papers')
      downloadBlob(response, '试卷管理.xlsx')
    },
    filterQuestion(query, item) {
      return item.searchText.toLowerCase().indexOf(query.toLowerCase()) > -1
    },
    syncPaperQuestionsByBank() {
      const validIds = this.questionTransferData.map(item => item.key)
      this.form.questionIds = (this.form.questionIds || []).filter(id => validIds.includes(id))
    },
    knowledgePointName(id) {
      const item = this.knowledgePoints.find(point => point.id === id)
      return item ? item.name : '未分类'
    },
    bankName(id) {
      const item = this.banks.find(bank => bank.id === id)
      return item ? item.name : '默认题库'
    },
    canManageBank(bankId) {
      const bank = this.banks.find(item => item.id === bankId)
      return this.isAdmin || !!(bank && bank.manageable)
    },
    paperQuestionCount(row) {
      return row && row.questionIds ? row.questionIds.length : 0
    },
    numericScore(score) {
      const value = Number(score)
      return Number.isFinite(value) && value >= 0 ? value : 0
    },
    questionScore(score) {
      const value = Number(score)
      return Number.isFinite(value) && value > 0 ? value : 1
    },
    scoreText(score) {
      return this.numericScore(score).toString()
    },
    plainText(html) {
      const div = document.createElement('div')
      div.innerHTML = html || ''
      const text = div.textContent || div.innerText || ''
      return text.length > 46 ? `${text.slice(0, 46)}...` : text
    }
  }
}
</script>

<style scoped>
.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.danger-text {
  color: #f56c6c;
}
.score-summary-line {
  align-items: baseline;
  color: #8a96a8;
  display: flex;
  gap: 10px;
}
.score-summary-line strong {
  color: #1f2d3d;
  font-size: 22px;
}
.question-transfer {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 960px;
  width: 100%;
}
.question-transfer /deep/ .el-transfer-panel {
  flex: 0 0 410px;
  width: 410px;
}
.question-transfer /deep/ .el-transfer-panel__body {
  height: 420px;
}
.question-transfer /deep/ .el-transfer-panel__list.is-filterable {
  height: 314px;
}
.question-transfer /deep/ .el-transfer__buttons {
  display: flex;
  flex: 0 0 150px;
  flex-direction: column;
  gap: 12px;
  padding: 0 18px;
}
.question-transfer /deep/ .el-transfer__button {
  display: block;
  margin: 0;
  width: 112px;
}
.question-transfer /deep/ .el-transfer-panel__item.el-checkbox {
  display: block;
}
.question-transfer /deep/ .el-checkbox__label {
  max-width: 340px;
  overflow: hidden;
  text-overflow: ellipsis;
  vertical-align: middle;
  white-space: nowrap;
}
.question-transfer-form-item /deep/ .el-form-item__content {
  overflow-x: auto;
}
@media (max-width: 1280px) {
  .paper-dialog /deep/ .el-dialog {
    width: 94vw !important;
  }
}
</style>
