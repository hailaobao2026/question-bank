<template>
  <div class="page">
    <div class="page-head">
      <h2 class="page-title">错题本</h2>
      <el-button
        type="danger"
        plain
        :disabled="!list.length"
        @click="clearAllWrongQuestions">
        一键清除错题
      </el-button>
    </div>
    <el-table class="panel" :data="list">
      <el-table-column label="题目名称" min-width="360">
        <template slot-scope="{ row }">{{ plainText(row.questionTitle) }}</template>
      </el-table-column>
      <el-table-column prop="wrongCount" label="错误次数" width="120" />
      <el-table-column label="最近出错" width="190">
        <template slot-scope="{ row }">{{ formatDateTime(row.lastWrongAt) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="280">
        <template slot-scope="{ row }">
          <el-button type="text" @click="openDetail(row)">查看详情</el-button>
          <el-button type="text" @click="mastered(row)">标记已掌握</el-button>
          <el-button type="text" class="danger-link" @click="removeWrongQuestion(row)">清除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog :visible.sync="detailVisible" title="错题详情" width="1080px" custom-class="wrong-detail-dialog">
      <div v-if="detail.question" class="wrong-detail">
        <div class="detail-hero">
          <div class="hero-copy">
            <div class="hero-tags">
              <el-tag type="danger">错题</el-tag>
              <el-tag type="warning">错误 {{ detail.wrongQuestion && detail.wrongQuestion.wrongCount }} 次</el-tag>
            </div>
            <h3>{{ plainText(detail.question.title) }}</h3>
            <p>查看正确答案、题目解析和历史作答记录，复盘这道题为什么会错。</p>
          </div>
          <div class="hero-actions">
            <AiAnswerButton :question="detail.question" inline :show-question="false" />
          </div>
        </div>

        <div class="detail-grid">
          <section class="detail-card main-card">
            <div class="section-title">
              <span>题目</span>
            </div>
            <div class="question-title rich-content" v-html="detail.question.title" />
            <div v-if="detail.options && detail.options.length" class="option-list">
              <div v-for="option in detail.options" :key="option.optionKey" class="option-item">
                <strong>{{ option.optionKey }}</strong>
                <span>{{ option.optionText }}</span>
              </div>
            </div>
            <div class="answer-compare">
              <div class="answer-box correct-answer">
                <span>{{ detail.question.type === 'DRAWING' ? '参考答案' : '正确答案' }}</span>
                <div v-if="detail.question.type === 'DRAWING'" class="rich-content" v-html="detail.question.correctAnswer" />
                <strong v-else>{{ detail.question.correctAnswer }}</strong>
              </div>
              <div class="answer-box analysis-answer">
                <span>解析</span>
                <div class="rich-content" v-html="detail.question.analysis || '暂无解析'" />
              </div>
            </div>
          </section>

          <aside class="detail-card history-card">
            <div class="section-title">
              <span>历史作答</span>
              <small>{{ (detail.histories || []).length }} 条记录</small>
            </div>
            <div v-if="detail.histories && detail.histories.length" class="history-list">
              <div v-for="item in detail.histories" :key="item.id || `${item.answeredAt}-${item.userAnswer}`" class="history-item">
                <div>
                  <img v-if="isImageAnswer(item.userAnswer)" class="history-answer-image" :src="item.userAnswer" alt="作图答案">
                  <strong v-else>{{ item.userAnswer || '未作答' }}</strong>
                  <span>{{ item.examRecordId ? '模拟考试' : '章节练习' }}</span>
                </div>
                <div>
                  <el-tag size="mini" :type="item.correct ? 'success' : 'danger'">{{ item.correct ? '正确' : '错误' }}</el-tag>
                  <small>{{ formatDateTime(item.answeredAt) }}</small>
                </div>
              </div>
            </div>
            <el-empty v-else description="暂无作答记录" />
          </aside>
        </div>
        <div class="mobile-history">
          <h3 class="history-title">历史作答记录</h3>
          <el-table :data="detail.histories || []" border>
            <el-table-column label="作答时间" min-width="180">
              <template slot-scope="{ row }">{{ formatDateTime(row.answeredAt) }}</template>
            </el-table-column>
            <el-table-column label="你的答案" min-width="120">
              <template slot-scope="{ row }">
                <img v-if="isImageAnswer(row.userAnswer)" class="history-answer-image" :src="row.userAnswer" alt="作图答案">
                <span v-else>{{ row.userAnswer || '未作答' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="结果" width="100">
              <template slot-scope="{ row }">
                <el-tag :type="row.correct ? 'success' : 'danger'">{{ row.correct ? '正确' : '错误' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="来源" width="100">
              <template slot-scope="{ row }">{{ row.examRecordId ? '模拟考试' : '章节练习' }}</template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!detail.histories || !detail.histories.length" description="暂无作答记录" />
        </div>
      </div>
      <span slot="footer">
        <el-button @click="detailVisible = false">关闭</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import AiAnswerButton from '../../components/AiAnswerButton.vue'
import { clearWrongQuestions, deleteWrongQuestion, fetchWrongQuestionDetail, fetchWrongQuestions, markWrongMastered } from '../../api'
import { formatDateTime } from '../../utils/date'

export default {
  components: { AiAnswerButton },
  data() { return { list: [], detailVisible: false, detail: {} } },
  created() { this.load() },
  methods: {
    async load() { this.list = await fetchWrongQuestions() },
    async openDetail(row) {
      this.detail = await fetchWrongQuestionDetail(row.id)
      this.detailVisible = true
    },
    async mastered(row) { await markWrongMastered(row.id); this.$message.success('已标记掌握'); this.load() },
    async removeWrongQuestion(row) {
      await this.$confirm('确认从错题本中清除这道题吗？不会删除题库中的题目。', '清除确认', { type: 'warning' })
      await deleteWrongQuestion(row.id)
      this.$message.success('已清除错题')
      if (this.detail && this.detail.wrongQuestion && this.detail.wrongQuestion.id === row.id) {
        this.detailVisible = false
        this.detail = {}
      }
      this.load()
    },
    async clearAllWrongQuestions() {
      await this.$confirm('确认一键清空错题本吗？不会删除题库中的题目。', '清除确认', { type: 'warning' })
      await clearWrongQuestions()
      this.$message.success('已清空错题本')
      this.detailVisible = false
      this.detail = {}
      this.load()
    },
    optionText(option) {
      return option.optionText ? `${option.optionKey}. ${option.optionText}` : option.optionKey
    },
    formatDateTime,
    isImageAnswer(answer) {
      return typeof answer === 'string' && answer.startsWith('data:image/')
    },
    plainText(html) {
      const div = document.createElement('div')
      div.innerHTML = html || ''
      const text = div.textContent || div.innerText || ''
      return text.length > 90 ? `${text.slice(0, 90)}...` : text
    }
  }
}
</script>

<style scoped>
.page-head {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.danger-link.el-button--text {
  color: #f56c6c;
}

.danger-link.el-button--text:hover,
.danger-link.el-button--text:focus {
  color: #dd3b3b;
}

.wrong-detail {
  display: grid;
  gap: 18px;
}

.detail-hero {
  align-items: flex-start;
  background: #f8fbff;
  border: 1px solid #e2ebf5;
  border-radius: 10px;
  display: grid;
  gap: 16px;
  padding: 18px;
}

.hero-tags {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.hero-copy h3 {
  color: #1f2d3d;
  font-size: 20px;
  line-height: 1.5;
  margin: 0;
}

.hero-copy p {
  color: #7a8798;
  line-height: 1.6;
  margin: 8px 0 0;
}

.hero-actions {
  display: flex;
  justify-content: flex-start;
}

.hero-actions /deep/ .ai-entry {
  width: 100%;
}

.detail-grid {
  align-items: start;
  display: grid;
  gap: 16px;
  grid-template-columns: minmax(0, 1fr) 330px;
}

.detail-card {
  background: #ffffff;
  border: 1px solid #e5ebf2;
  border-radius: 10px;
  padding: 18px;
}

.section-title {
  align-items: center;
  display: flex;
  justify-content: space-between;
  margin-bottom: 14px;
}

.section-title span {
  color: #1f2d3d;
  font-size: 17px;
  font-weight: 800;
}

.section-title small {
  color: #8a96a8;
}

.question-title {
  color: #243244;
  font-size: 18px;
  font-weight: 800;
  line-height: 1.7;
}

.option-list {
  display: grid;
  gap: 10px;
  margin-top: 16px;
}

.option-item {
  align-items: flex-start;
  background: #f8fafc;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  display: grid;
  gap: 10px;
  grid-template-columns: 34px minmax(0, 1fr);
  padding: 11px 12px;
}

.option-item strong {
  align-items: center;
  background: #eef6ff;
  border-radius: 6px;
  color: #2b7de9;
  display: inline-flex;
  height: 28px;
  justify-content: center;
  width: 28px;
}

.option-item span {
  color: #4b5b70;
  line-height: 1.6;
}

.answer-compare {
  display: grid;
  gap: 12px;
  grid-template-columns: 180px minmax(0, 1fr);
  margin-top: 16px;
}

.answer-box {
  background: #f8fafc;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  padding: 14px;
}

.answer-box span {
  color: #7a8798;
  display: block;
  font-weight: 700;
  margin-bottom: 8px;
}

.correct-answer {
  background: #f0fff8;
  border-color: #b7ebcf;
}

.correct-answer strong {
  color: #1f8f4d;
  font-size: 24px;
}

.analysis-answer {
  background: #fbfdff;
}

.history-card {
  max-height: 620px;
  overflow: auto;
}

.history-list {
  display: grid;
  gap: 10px;
}

.history-item {
  background: #fafcff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  display: grid;
  gap: 10px;
  padding: 12px;
}

.history-item > div {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 10px;
}

.history-item strong {
  color: #1f2d3d;
  font-size: 16px;
}

.history-answer-image {
  display: block;
  max-width: 120px;
  max-height: 90px;
  border: 1px solid #dfe7ef;
  border-radius: 6px;
  object-fit: contain;
}

.history-item span,
.history-item small {
  color: #7a8798;
}

.mobile-history {
  display: none;
}

/deep/ .wrong-detail-dialog .el-dialog__body {
  padding-top: 12px;
}

/deep/ .wrong-detail-dialog .el-dialog__footer {
  border-top: 1px solid #eef2f7;
  padding-top: 16px;
}

@media (max-width: 980px) {
  .detail-hero,
  .detail-grid {
    grid-template-columns: 1fr;
  }

  .hero-actions {
    justify-content: flex-start;
  }

  .history-card {
    display: none;
  }

  .mobile-history {
    display: block;
  }

  .answer-compare {
    grid-template-columns: 1fr;
  }
}
</style>
