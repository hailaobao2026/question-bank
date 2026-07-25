<template>
  <div class="page">
    <div class="toolbar">
      <h2 class="page-title">题目管理</h2>
      <div class="toolbar-actions">
        <el-button v-if="isAdmin" icon="el-icon-download" @click="exportExcel">导出 Excel</el-button>
        <el-button icon="el-icon-download" @click="downloadTemplate">下载模板</el-button>
        <el-upload
          action=""
          :disabled="!manageableBanks.length"
          :show-file-list="false"
          :http-request="uploadQuestions"
          accept=".xlsx,.csv">
          <el-button icon="el-icon-upload2" :disabled="!manageableBanks.length">导入题库</el-button>
        </el-upload>
        <el-button icon="el-icon-magic-stick" :disabled="!aiEnabled || !manageableBanks.length" @click="openAiGenerate">AI 生成题目</el-button>
        <el-button
          type="danger"
          plain
          icon="el-icon-delete"
          :disabled="!selectedQuestions.length"
          @click="batchRemove"
        >
          批量删除{{ selectedQuestions.length ? `(${selectedQuestions.length})` : '' }}
        </el-button>
        <el-button type="primary" icon="el-icon-plus" :disabled="!manageableBanks.length" @click="open()">新增题目</el-button>
      </div>
    </div>
    <el-alert
      class="import-tip"
      type="info"
      :closable="false"
      title="导入支持单选、多选、判断、填空、计算和作图题。格式：题库、知识点、试卷、题型、难度、分值、题干、A、B、C、D、E...、正确答案、解析；只有选择题需要填写选项。"
    />
    <el-form class="filter-panel filter-panel--single-line" :inline="true" :model="filters">
      <el-form-item label="题干">
        <el-input v-model="filters.keyword" clearable placeholder="输入题干关键词" @input="resetPage" />
      </el-form-item>
      <el-form-item label="题库">
        <el-select v-model="filters.bankId" filterable clearable placeholder="全部题库" @change="resetPage">
          <el-option v-for="bank in banks" :key="bank.id" :value="bank.id" :label="bank.name" />
        </el-select>
      </el-form-item>
      <el-form-item label="知识点">
        <el-select v-model="filters.knowledgePointId" filterable clearable placeholder="全部知识点" @change="resetPage">
          <el-option v-for="item in knowledgePoints" :key="item.id" :value="item.id" :label="item.name" />
        </el-select>
      </el-form-item>
      <el-form-item label="题型">
        <el-select v-model="filters.type" filterable clearable placeholder="全部题型" @change="resetPage">
          <el-option label="单选题" value="SINGLE" />
          <el-option label="多选题" value="MULTIPLE" />
          <el-option label="判断题" value="JUDGE" />
          <el-option label="填空题" value="FILL" />
          <el-option label="计算题" value="CALCULATION" />
          <el-option label="作图题" value="DRAWING" />
        </el-select>
      </el-form-item>
      <el-form-item label="难度">
        <el-select v-model="filters.difficulty" filterable clearable placeholder="全部难度" @change="resetPage">
          <el-option label="简单" value="EASY" />
          <el-option label="中等" value="MEDIUM" />
          <el-option label="困难" value="HARD" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table class="panel" :data="list" row-key="id" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="48" :selectable="rowSelectable" />
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column label="题库" width="150">
        <template slot-scope="{ row }">{{ bankName(row.bankId) }}</template>
      </el-table-column>
      <el-table-column label="知识点" width="140">
        <template slot-scope="{ row }">{{ knowledgePointName(row.knowledgePointId) }}</template>
      </el-table-column>
      <el-table-column label="题干" min-width="260">
        <template slot-scope="{ row }">{{ plainText(row.title) }}</template>
      </el-table-column>
      <el-table-column label="题型" width="100">
        <template slot-scope="{ row }">{{ questionTypeText(row.type) }}</template>
      </el-table-column>
      <el-table-column label="难度" width="100">
        <template slot-scope="{ row }">{{ difficultyText(row.difficulty) }}</template>
      </el-table-column>
      <el-table-column label="分值" width="90">
        <template slot-scope="{ row }">{{ scoreText(row.score) }}</template>
      </el-table-column>
      <el-table-column label="答案" min-width="120">
        <template slot-scope="{ row }">{{ answerSummary(row) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160">
        <template slot-scope="{ row }">
          <template v-if="canManageBank(row.bankId)">
            <el-button type="text" @click="open(row)">编辑</el-button>
            <el-button type="text" @click="remove(row)">删除</el-button>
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
    <el-dialog :visible.sync="visible" title="题目" width="720px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="题库" prop="bankId"><el-select  filterable v-model="form.bankId"><el-option v-for="bank in manageableBanks" :key="bank.id" :value="bank.id" :label="bank.name" /></el-select></el-form-item>
        <el-form-item label="知识点" prop="knowledgePointId"><el-select filterable v-model="form.knowledgePointId"><el-option v-for="item in knowledgePoints" :key="item.id" :value="item.id" :label="item.name" /></el-select></el-form-item>
        <el-form-item label="题型" prop="type">
          <el-select v-model="form.type">
            <el-option label="单选题" value="SINGLE" />
            <el-option label="多选题" value="MULTIPLE" />
            <el-option label="判断题" value="JUDGE" />
            <el-option label="填空题" value="FILL" />
            <el-option label="计算题" value="CALCULATION" />
            <el-option label="作图题" value="DRAWING" />
          </el-select>
        </el-form-item>
        <el-form-item label="难度" prop="difficulty"><el-select filterable v-model="form.difficulty"><el-option label="简单" value="EASY" /><el-option label="中等" value="MEDIUM" /><el-option label="困难" value="HARD" /></el-select></el-form-item>
        <el-form-item label="分值" prop="score">
          <el-input-number v-model="form.score" :min="0.5" :step="0.5" :precision="1" />
          <span class="score-tip">默认 1 分，按 0.5 分递增</span>
        </el-form-item>
        <el-form-item label="题干" prop="title">
          <div class="rich-editor-actions">
            <el-button size="mini" icon="el-icon-picture-outline" @click="$refs.titleImage.click()">插入图片</el-button>
            <el-button v-if="isChoiceQuestion" size="mini" icon="el-icon-scissors" @click="extractOptionsFromTitle">从题干提取选项</el-button>
            <input ref="titleImage" class="hidden-file" type="file" accept="image/*" @change="insertImage('title', $event)">
          </div>
          <el-input v-model="form.title" type="textarea" :rows="5" placeholder="只填写题目本身，不要把 A/B/C/D 选项写在题干里。" />
          <div v-if="form.title" class="rich-preview rich-content" v-html="form.title" />
        </el-form-item>
        <el-form-item v-if="isChoiceQuestion" label="选项">
          <div class="option-editor">
            <div v-for="(option, index) in form.options" :key="option.optionKey" class="option-row">
              <el-tag class="option-key">{{ option.optionKey }}</el-tag>
              <el-input v-model="option.optionText" placeholder="请输入选项内容" />
              <el-button
                class="option-delete"
                icon="el-icon-delete"
                circle
                :disabled="form.options.length <= 2"
                @click="removeOption(index)"
              />
            </div>
            <el-button plain icon="el-icon-plus" @click="addOption">增加选项</el-button>
            <p class="option-tip">选项会按 A、B、C、D、E... 自动编号，前台只展示这里录入的选项数量。</p>
          </div>
        </el-form-item>
        <el-form-item label="正确答案" prop="correctAnswer">
          <el-select v-if="form.type === 'SINGLE'" v-model="form.correctAnswer" placeholder="选择正确选项">
            <el-option v-for="option in validOptions" :key="option.optionKey" :label="optionLabel(option)" :value="option.optionKey" />
          </el-select>
          <el-checkbox-group v-else-if="form.type === 'MULTIPLE'" v-model="answerKeys">
            <el-checkbox v-for="option in validOptions" :key="option.optionKey" :label="option.optionKey">
              {{ optionLabel(option) }}
            </el-checkbox>
          </el-checkbox-group>
          <el-radio-group v-else-if="form.type === 'JUDGE'" v-model="form.correctAnswer">
            <el-radio label="正确">正确</el-radio>
            <el-radio label="错误">错误</el-radio>
          </el-radio-group>
          <div v-else>
            <div v-if="form.type === 'DRAWING'" class="rich-editor-actions">
              <el-button size="mini" icon="el-icon-picture-outline" @click="$refs.answerImage.click()">插入参考答案图片</el-button>
              <input ref="answerImage" class="hidden-file" type="file" accept="image/*" @change="insertImage('correctAnswer', $event)">
            </div>
            <el-input
              :key="`answer-${form.type}-${form.id || 'new'}`"
              v-model="form.correctAnswer"
              type="textarea"
              :rows="form.type === 'DRAWING' ? 5 : 3"
              :placeholder="subjectiveAnswerPlaceholder"
            />
            <div v-if="form.type === 'DRAWING' && hasRichAnswerPreview" class="answer-preview">
              <span class="preview-label">参考答案预览</span>
              <div class="rich-preview rich-content" v-html="form.correctAnswer" />
            </div>
            <p v-if="form.type === 'FILL' || form.type === 'CALCULATION'" class="option-tip">多个可接受答案请使用 || 分隔。</p>
            <p v-if="form.type === 'DRAWING'" class="option-tip">作图题保存参考答案，考生可上传图片作答，系统标记为需人工核对。</p>
          </div>
        </el-form-item>
        <el-form-item label="解析">
          <div class="rich-editor-actions">
            <el-button size="mini" icon="el-icon-picture-outline" @click="$refs.analysisImage.click()">插入图片</el-button>
            <el-button
              size="mini"
              icon="el-icon-video-camera"
              :loading="analysisVideoUploading"
              @click="$refs.analysisVideo.click()"
            >插入视频</el-button>
            <input ref="analysisImage" class="hidden-file" type="file" accept="image/*" @change="insertImage('analysis', $event)">
            <input ref="analysisVideo" class="hidden-file" type="file" accept="video/mp4,video/webm" @change="insertAnalysisVideo">
          </div>
          <el-input v-model="form.analysis" type="textarea" :rows="5" placeholder="可输入文字，也可插入图片或视频。支持 HTML 内容。" />
          <p class="option-tip">视频支持 MP4、WebM，最大 20MB、最长 10 分钟、最高 1920×1080。</p>
          <div v-if="form.analysis" class="rich-preview rich-content" v-html="form.analysis" />
        </el-form-item>
      </el-form>
      <span slot="footer"><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></span>
    </el-dialog>
    <el-dialog :visible.sync="importVisible" title="导入结果" width="640px">
      <p>总行数：{{ importResult.totalRows }}，成功：{{ importResult.successCount }}，失败：{{ importResult.failedCount }}</p>
      <el-alert v-if="!importResult.failedCount" type="success" :closable="false" title="题库导入完成" />
      <el-table v-else :data="importErrors" max-height="280">
        <el-table-column prop="error" label="错误信息" />
      </el-table>
      <span slot="footer"><el-button type="primary" @click="importVisible=false">知道了</el-button></span>
    </el-dialog>
    <el-dialog :visible.sync="aiVisible" title="AI 生成题目" width="680px">
      <el-alert
        type="info"
        :closable="false"
        title="AI 会生成题干、选项、答案和解析，并直接写入题库。建议生成后抽查一下答案和解析。"
      />
      <el-form ref="aiFormRef" class="ai-generate-form" :model="aiForm" :rules="aiRules" label-width="90px">
        <el-form-item label="生成要求" prop="requirement">
          <el-input
            v-model="aiForm.requirement"
            type="textarea"
            :rows="4"
            maxlength="200"
            show-word-limit
            placeholder="例如：生成 Java 集合相关的多选题，考察 List、Set、Map 的区别，适合初学者"
          />
        </el-form-item>
        <el-form-item label="数量" prop="count">
          <el-input-number v-model="aiForm.count" :min="1" :max="50" />
        </el-form-item>
        <el-form-item label="题库" prop="bankId">
          <el-select v-model="aiForm.bankId" filterable placeholder="请选择题库" style="width:100%">
            <el-option v-for="bank in manageableBanks" :key="bank.id" :value="bank.id" :label="bank.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="知识点" prop="knowledgePointId">
          <el-select v-model="aiForm.knowledgePointId" filterable placeholder="请选择知识点" style="width:100%">
            <el-option v-for="item in knowledgePoints" :key="item.id" :value="item.id" :label="item.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="题型">
          <el-select v-model="aiForm.type" clearable placeholder="让 AI 判断" style="width:100%">
            <el-option label="单选题" value="SINGLE" />
            <el-option label="多选题" value="MULTIPLE" />
            <el-option label="判断题" value="JUDGE" />
            <el-option label="填空题" value="FILL" />
            <el-option label="计算题" value="CALCULATION" />
          </el-select>
        </el-form-item>
        <el-form-item label="难度">
          <el-select v-model="aiForm.difficulty" filterable clearable placeholder="让 AI 判断" style="width:100%">
            <el-option label="简单" value="EASY" />
            <el-option label="中等" value="MEDIUM" />
            <el-option label="困难" value="HARD" />
          </el-select>
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="aiVisible=false">取消</el-button>
        <el-button type="primary" :loading="aiGenerating" @click="generateByAi">生成并入库</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteQuestion, downloadQuestionImportTemplate, exportAdminModule, fetchKnowledgePoints, fetchQuestionBanks, fetchQuestions, generateAiQuestions, importQuestions, saveQuestion, uploadQuestionAnalysisVideo } from '../../api'
import { asList, asPage } from '../../utils/list'
import { ensureAiReady } from '../../utils/aiAccess'
import { difficultyText, questionTypeText } from '../../utils/dicts'
import { downloadBlob } from '../../utils/download'

export default {
  data() {
    return {
      list: [],
      total: 0,
      banks: [],
      knowledgePoints: [],
      visible: false,
      importVisible: false,
      aiVisible: false,
      aiGenerating: false,
      analysisVideoUploading: false,
      suppressTypeReset: false,
      importResult: { totalRows: 0, successCount: 0, failedCount: 0, errors: [] },
      form: {},
      selectedQuestions: [],
      aiForm: { requirement: '', count: 5, bankId: '', knowledgePointId: '', type: '', difficulty: '' },
      aiRules: {
        requirement: [
          { required: true, message: '请输入生成要求', trigger: 'blur' },
          { min: 4, max: 200, message: '生成要求为 4-200 个字符', trigger: 'blur' }
        ],
        count: [
          { required: true, message: '请输入数量', trigger: 'change' },
          { type: 'number', min: 1, max: 50, message: '数量必须在 1-50 之间', trigger: 'change' }
        ],
        knowledgePointId: [
          { required: true, message: '请选择知识点', trigger: 'change' }
        ],
        bankId: [
          { required: true, message: '请选择题库', trigger: 'change' }
        ]
      },
      rules: {
        bankId: [
          { required: true, message: '请选择题库', trigger: 'change' }
        ],
        knowledgePointId: [
          { required: true, message: '请选择知识点', trigger: 'change' }
        ],
        type: [
          { required: true, message: '请选择题型', trigger: 'change' }
        ],
        difficulty: [
          { required: true, message: '请选择难度', trigger: 'change' }
        ],
        score: [
          { required: true, message: '请输入题目分值', trigger: 'change' }
        ],
        title: [
          { required: true, message: '请输入题干', trigger: 'blur' }
        ],
        correctAnswer: [
          { required: true, message: '请选择或填写正确答案', trigger: 'change' }
        ]
      },
      filters: { keyword: '', bankId: '', knowledgePointId: '', type: '', difficulty: '' },
      page: { current: 1, size: 10 }
    }
  },
  async created() {
    const [knowledgePoints, banks] = await Promise.all([fetchKnowledgePoints(), fetchQuestionBanks()])
    this.knowledgePoints = asList(knowledgePoints)
    this.banks = asList(banks)
    this.load()
  },
  watch: {
    'form.type'(value, oldValue) {
      if (!value || value === oldValue || this.suppressTypeReset) return
      if (!['SINGLE', 'MULTIPLE'].includes(value)) {
        this.form.options = []
        if (value === 'JUDGE' && !['正确', '错误'].includes(this.form.correctAnswer)) {
          this.form.correctAnswer = '正确'
        } else if (oldValue) {
          this.form.correctAnswer = ''
        }
        return
      }
      if (!this.form.options || this.form.options.length < 2) {
        this.form.options = this.defaultOptions()
      }
      if (value === 'MULTIPLE') {
        this.answerKeys = this.splitAnswer(this.form.correctAnswer)
      } else if (!this.validOptions.some(option => option.optionKey === this.form.correctAnswer)) {
        this.form.correctAnswer = ''
      }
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
    importErrors() {
      return this.importResult.errors.map(error => ({ error }))
    },
    isChoiceQuestion() {
      return this.form.type === 'SINGLE' || this.form.type === 'MULTIPLE'
    },
    subjectiveAnswerPlaceholder() {
      if (this.form.type === 'FILL') return '填写标准答案；多个可接受答案使用 || 分隔'
      if (this.form.type === 'CALCULATION') return '填写最终标准结果；多个等价结果使用 || 分隔'
      if (this.form.type === 'DRAWING') return '在这里输入作图要求、评分要点，也可以插入参考答案图片'
      return '请输入标准答案'
    },
    hasRichAnswerPreview() {
      return /<[a-z][\s\S]*>/i.test(this.form.correctAnswer || '')
    },
    validOptions() {
      return (this.form.options || []).filter(option => option.optionText && option.optionText.trim())
    },
    answerKeys: {
      get() {
        return this.splitAnswer(this.form.correctAnswer)
      },
      set(value) {
        this.form.correctAnswer = value.slice().sort().join(',')
      }
    }
  },
  methods: {
    questionTypeText,
    difficultyText,
    async load() {
      const result = asPage(await fetchQuestions({
        title: this.filters.keyword,
        bankId: this.filters.bankId,
        knowledgePointId: this.filters.knowledgePointId,
        type: this.filters.type,
        difficulty: this.filters.difficulty,
        current: this.page.current,
        size: this.page.size
      }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
      this.selectedQuestions = []
    },
    handleSelectionChange(selection) {
      this.selectedQuestions = selection
    },
    rowSelectable(row) {
      return this.canManageBank(row.bankId)
    },
    canManageBank(bankId) {
      const bank = this.banks.find(item => item.id === bankId)
      return this.isAdmin || !!(bank && bank.manageable)
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { keyword: '', bankId: '', knowledgePointId: '', type: '', difficulty: '' }
      this.resetPage()
    },
    async openAiGenerate() {
      if (!await ensureAiReady(this)) return
      const filteredBank = this.manageableBanks.find(bank => bank.id === this.filters.bankId)
      this.aiForm = { requirement: '', count: 5, bankId: (filteredBank && filteredBank.id) || (this.manageableBanks[0] && this.manageableBanks[0].id) || '', knowledgePointId: '', type: '', difficulty: '' }
      this.aiVisible = true
      this.$nextTick(() => this.$refs.aiFormRef && this.$refs.aiFormRef.clearValidate())
    },
    async generateByAi() {
      await this.$refs.aiFormRef.validate()
      if (!await ensureAiReady(this)) return
      this.aiGenerating = true
      try {
        const questions = await generateAiQuestions({
          requirement: this.aiForm.requirement.trim(),
          count: this.aiForm.count,
          bankId: this.aiForm.bankId,
          knowledgePointId: this.aiForm.knowledgePointId,
          type: this.aiForm.type || null,
          difficulty: this.aiForm.difficulty || null
        })
        this.aiVisible = false
        await this.load()
        this.$message.success(`AI 已生成并入库 ${questions.length} 道题目`)
      } finally {
        this.aiGenerating = false
      }
    },
    open(row = {}) {
      this.suppressTypeReset = true
      const isEdit = !!row.id
      const type = row.type || 'SINGLE'
      const options = ['SINGLE', 'MULTIPLE'].includes(type) ? this.normalizeOptions(row.options, isEdit) : []
      const filteredBank = this.manageableBanks.find(bank => bank.id === this.filters.bankId)
      this.form = {
        id: null,
        bankId: (filteredBank && filteredBank.id) || (this.manageableBanks[0] && this.manageableBanks[0].id),
        knowledgePointId: null,
        type: 'SINGLE',
        difficulty: 'EASY',
        score: 1,
        title: '',
        correctAnswer: '',
        analysis: '',
        status: 1,
        options: [],
        ...row,
        type,
        options,
        score: row.score == null ? 1 : Number(row.score)
      }
      this.visible = true
      this.$nextTick(() => {
        this.suppressTypeReset = false
        this.$refs.formRef && this.$refs.formRef.clearValidate()
      })
    },
    async save() {
      await this.$refs.formRef.validate()
      const payload = { ...this.form }
      payload.score = payload.score == null ? 1 : Number(payload.score)
      if (!['SINGLE', 'MULTIPLE'].includes(payload.type)) {
        payload.options = []
      } else {
        payload.options = this.normalizeOptionsForSave(payload.options)
        if (payload.options.length < 2) {
          this.$message.error('单选题和多选题至少需要 2 个选项')
          return
        }
        const validKeys = payload.options.map(option => option.optionKey)
        const answers = this.splitAnswer(payload.correctAnswer)
        if (!answers.length || answers.some(answer => !validKeys.includes(answer))) {
          this.$message.error('请选择有效的正确答案')
          return
        }
        payload.correctAnswer = payload.type === 'MULTIPLE' ? answers.sort().join(',') : answers[0]
      }
      await saveQuestion(payload)
      this.visible = false
      this.load()
    },
    async remove(row) { await this.$confirm('确认删除这道题？'); await deleteQuestion(row.id); this.load() },
    async batchRemove() {
      if (!this.selectedQuestions.length) {
        this.$message.warning('请先选择要删除的题目')
        return
      }
      await this.$confirm(`确认删除选中的 ${this.selectedQuestions.length} 道题目？`, '批量删除确认', {
        type: 'warning'
      })
      await Promise.all(this.selectedQuestions.map(question => deleteQuestion(question.id)))
      this.selectedQuestions = []
      await this.load()
      this.$message.success('已删除选中的题目')
    },
    insertImage(field, event) {
      const file = event.target.files[0]
      event.target.value = ''
      if (!file) return
      if (!file.type.startsWith('image/')) {
        this.$message.error('请选择图片文件')
        return
      }
      if (file.size > 2 * 1024 * 1024) {
        this.$message.error('单张图片不能超过 2MB')
        return
      }
      const reader = new FileReader()
      reader.onload = () => {
        const imageHtml = `<p><img src="${reader.result}" alt="题目图片"></p>`
        this.form[field] = `${this.form[field] || ''}${imageHtml}`
      }
      reader.readAsDataURL(file)
    },
    async insertAnalysisVideo(event) {
      const file = event.target.files[0]
      event.target.value = ''
      if (!file) return
      const allowedTypes = ['video/mp4', 'video/webm']
      if (!allowedTypes.includes(file.type)) {
        this.$message.error('仅支持 MP4 或 WebM 视频')
        return
      }
      if (file.size > 20 * 1024 * 1024) {
        this.$message.error('解析视频不能超过 20MB')
        return
      }
      this.analysisVideoUploading = true
      try {
        const metadata = await this.readVideoMetadata(file)
        if (metadata.durationSeconds > 600) {
          this.$message.error('视频时长不能超过 10 分钟')
          return
        }
        if (metadata.width > 1920 || metadata.height > 1080) {
          this.$message.error('视频分辨率不能超过 1920×1080')
          return
        }
        const result = await uploadQuestionAnalysisVideo(file, metadata)
        const videoHtml = `<p><video controls playsinline preload="metadata" src="${result.url}"></video></p>`
        this.form.analysis = `${this.form.analysis || ''}${videoHtml}`
        this.$message.success('解析视频已插入')
      } catch (error) {
        if (!error.response) {
          this.$message.error(error.message || '无法读取视频信息')
        }
      } finally {
        this.analysisVideoUploading = false
      }
    },
    readVideoMetadata(file) {
      return new Promise((resolve, reject) => {
        const video = document.createElement('video')
        const objectUrl = URL.createObjectURL(file)
        const cleanup = () => {
          URL.revokeObjectURL(objectUrl)
          video.removeAttribute('src')
          video.load()
        }
        video.preload = 'metadata'
        video.onloadedmetadata = () => {
          const metadata = {
            durationSeconds: Math.max(1, Math.ceil(video.duration)),
            width: video.videoWidth,
            height: video.videoHeight
          }
          cleanup()
          if (!Number.isFinite(metadata.durationSeconds) || !metadata.width || !metadata.height) {
            reject(new Error('无法识别视频时长或分辨率'))
            return
          }
          resolve(metadata)
        }
        video.onerror = () => {
          cleanup()
          reject(new Error('视频文件无法播放或格式不受支持'))
        }
        video.src = objectUrl
      })
    },
    plainText(html) {
      const text = this.fullPlainText(html)
      return text.length > 80 ? `${text.slice(0, 80)}...` : text
    },
    fullPlainText(html) {
      const div = document.createElement('div')
      div.innerHTML = html || ''
      return div.textContent || div.innerText || ''
    },
    knowledgePointName(id) {
      const item = this.knowledgePoints.find(point => point.id === id)
      return item ? item.name : '-'
    },
    bankName(id) {
      const item = this.banks.find(bank => bank.id === id)
      return item ? item.name : '默认题库'
    },
    optionLabel(option) {
      return option.optionText ? `${option.optionKey}. ${option.optionText}` : option.optionKey
    },
    scoreText(score) {
      return score == null ? '1' : Number(score).toString()
    },
    answerSummary(row) {
      if (row.type === 'DRAWING') return '参考图/作图要点'
      const text = this.fullPlainText(row.correctAnswer)
      return text.length > 24 ? `${text.slice(0, 24)}...` : text
    },
    splitAnswer(answer) {
      if (!answer) return []
      return String(answer).split(',').map(item => item.trim()).filter(Boolean)
    },
    defaultOptions() {
      return ['A', 'B', 'C', 'D'].map((key, index) => ({ optionKey: key, optionText: '', sortOrder: index + 1 }))
    },
    normalizeOptions(options = [], isEdit = false) {
      const source = options && options.length ? options : (isEdit ? [] : this.defaultOptions())
      return source.map((option, index) => ({
        id: option.id,
        optionKey: this.optionKey(index),
        optionText: option.optionText || '',
        sortOrder: index + 1
      }))
    },
    normalizeOptionsForSave(options = []) {
      return options
        .map((option, index) => ({
          optionKey: this.optionKey(index),
          optionText: option.optionText ? option.optionText.trim() : '',
          sortOrder: index + 1
        }))
        .filter(option => option.optionText)
    },
    optionKey(index) {
      return String.fromCharCode(65 + index)
    },
    addOption() {
      if (!this.form.options) this.form.options = []
      if (this.form.options.length >= 26) {
        this.$message.warning('最多支持 26 个选项')
        return
      }
      this.form.options.push({ optionKey: this.optionKey(this.form.options.length), optionText: '', sortOrder: this.form.options.length + 1 })
    },
    removeOption(index) {
      this.form.options.splice(index, 1)
      this.form.options = this.normalizeOptions(this.form.options, true)
      const validKeys = this.form.options.map(option => option.optionKey)
      const answers = this.splitAnswer(this.form.correctAnswer).filter(answer => validKeys.includes(answer))
      this.form.correctAnswer = this.form.type === 'MULTIPLE' ? answers.join(',') : (answers[0] || '')
    },
    extractOptionsFromTitle() {
      const text = this.fullPlainText(this.form.title || '')
      const matches = Array.from(text.matchAll(/\b([A-Z])[\.\、．]\s*/g))
      if (matches.length < 2 || matches[0][1] !== 'A') {
        this.$message.warning('没有识别到 A. B. C. 这种连续选项格式')
        return
      }
      const options = []
      for (let index = 0; index < matches.length; index += 1) {
        const expectedKey = this.optionKey(index)
        const current = matches[index]
        const next = matches[index + 1]
        if (current[1] !== expectedKey) break
        const start = current.index + current[0].length
        const end = next ? next.index : text.length
        const optionText = text.slice(start, end).trim()
        if (optionText) {
          options.push({ optionKey: expectedKey, optionText, sortOrder: index + 1 })
        }
      }
      if (options.length < 2) {
        this.$message.warning('至少需要识别到 2 个选项')
        return
      }
      this.form.title = text.slice(0, matches[0].index).trim()
      this.form.options = options
      const validKeys = options.map(option => option.optionKey)
      const answers = this.splitAnswer(this.form.correctAnswer).filter(answer => validKeys.includes(answer))
      this.form.correctAnswer = this.form.type === 'MULTIPLE' ? answers.join(',') : (answers[0] || '')
      this.$message.success(`已提取 ${options.length} 个选项`)
    },
    async uploadQuestions(request) {
      const filteredBank = this.manageableBanks.find(bank => bank.id === this.filters.bankId)
      const bankId = (filteredBank && filteredBank.id) || (this.manageableBanks[0] && this.manageableBanks[0].id)
      if (!bankId) {
        this.$message.warning('请先创建或选择题库')
        return
      }
      this.importResult = await importQuestions(request.file, bankId)
      this.importVisible = true
      this.load()
    },
    async exportExcel() {
      const response = await exportAdminModule('questions')
      downloadBlob(response, '题目管理.xlsx')
    },
    async downloadTemplate() {
      const response = await downloadQuestionImportTemplate()
      downloadBlob(response, '题库导入模板.xlsx')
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
.import-tip {
  margin-bottom: 14px;
}
.rich-editor-actions {
  margin-bottom: 8px;
}
.hidden-file {
  display: none;
}
.rich-preview {
  margin-top: 10px;
  padding: 12px;
  border: 1px dashed #d8e0ea;
  border-radius: 6px;
  background: #f8fafc;
}

.answer-preview {
  margin-top: 12px;
}

.answer-preview .rich-preview {
  margin-top: 6px;
}

.preview-label {
  color: #7b8798;
  font-size: 13px;
  font-weight: 600;
}

.option-editor {
  display: grid;
  gap: 10px;
}

.option-row {
  align-items: center;
  display: grid;
  gap: 10px;
  grid-template-columns: 44px minmax(0, 1fr) 36px;
}

.option-key {
  justify-content: center;
  text-align: center;
}

.option-tip {
  color: #8a96a8;
  font-size: 13px;
  line-height: 1.6;
  margin: 0;
}

.score-tip {
  color: #8a96a8;
  font-size: 13px;
  margin-left: 10px;
}

.option-delete.el-button {
  align-items: center;
  background: #fff;
  border-color: #dbe4ef;
  color: #8a96a8;
  display: inline-flex;
  height: 34px;
  justify-content: center;
  padding: 0;
  transition: all 0.18s ease;
  width: 34px;
}

.option-delete.el-button:hover,
.option-delete.el-button:focus {
  background: #fff5f5;
  border-color: #ffb4b4;
  color: #e05252;
}

.option-delete.el-button.is-disabled,
.option-delete.el-button.is-disabled:hover,
.option-delete.el-button.is-disabled:focus {
  background: #f8fafc;
  border-color: #edf1f6;
  color: #c2cad6;
}
</style>
