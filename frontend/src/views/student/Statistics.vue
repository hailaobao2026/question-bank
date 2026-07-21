<template>
  <div class="page">
    <h2 class="page-title">成绩分析</h2>
    <div class="stat-grid">
      <div class="stat-card"><span class="muted">答题量</span><strong>{{ data.answerCount || 0 }}</strong></div>
      <div class="stat-card"><span class="muted">正确率</span><strong>{{ data.accuracy || 0 }}%</strong></div>
      <div class="stat-card"><span class="muted">错题数</span><strong>{{ data.wrongCount || 0 }}</strong></div>
      <div class="stat-card"><span class="muted">近期考试</span><strong>{{ (data.recentExams || []).length }}</strong></div>
    </div>
    <div v-if="aiAnalysis" class="panel ai-score-panel">
      <div class="ai-score-title">
        <span><i class="el-icon-magic-stick" /></span>
        <div>
          <h3>AI 成绩解析</h3>
          <p class="muted">基于你的答题量、正确率、最近考试和错题情况生成。</p>
        </div>
      </div>
      <div class="ai-score-content">{{ aiAnalysis }}</div>
    </div>
    <div class="panel" style="margin-top:16px">
      <div class="panel-head">
        <h3>最近考试</h3>
        <el-button
          type="danger"
          plain
          size="mini"
          :disabled="!(data.recentExams || []).length"
          @click="clearRecentExams">
          一键清除最近考试
        </el-button>
      </div>
      <el-table :data="data.recentExams || []">
        <el-table-column prop="paperName" label="试卷名称" />
        <el-table-column prop="score" label="得分" />
        <el-table-column prop="totalScore" label="总分" />
        <el-table-column label="排名" min-width="140">
          <template slot-scope="{ row }">{{ rankText(row.ranking) }}</template>
        </el-table-column>
        <el-table-column label="历史对比" min-width="170">
          <template slot-scope="{ row }">{{ personalCompareText(row.ranking) }}</template>
        </el-table-column>
        <el-table-column label="提交时间" width="190">
          <template slot-scope="{ row }">{{ formatDateTime(row.submitTime) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="230">
          <template slot-scope="{ row }">
            <el-button type="text" @click="openReview(row)">复习</el-button>
            <el-button
              type="text"
              :disabled="!aiEnabled"
              :loading="aiLoadingId === row.id"
              @click="analyzeScore(row)">
              AI分析
            </el-button>
            <el-button type="text" class="danger-link" @click="deleteRecentExam(row)">清除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog :visible.sync="reviewVisible" :title="reviewTitle" width="900px">
      <section v-if="reviewRanking && reviewRanking.currentRank" class="rank-panel compact">
        <div class="rank-card primary">
          <span>本次试卷排名</span>
          <strong>第 {{ reviewRanking.currentRank }} 名</strong>
          <p>共 {{ reviewRanking.currentRankTotal }} 次有效作答</p>
        </div>
        <div class="rank-card">
          <span>和其他用户比</span>
          <strong>第 {{ reviewRanking.userBestRank }} / {{ reviewRanking.userBestRankTotal }}</strong>
          <p>按最好成绩统计，已超过 {{ reviewRanking.beatUserCount }} 人</p>
        </div>
        <div class="rank-card">
          <span>个人历史</span>
          <strong>第 {{ reviewRanking.attemptNo }} 次</strong>
          <p>最高 {{ reviewRanking.bestScore }} 分，平均 {{ reviewRanking.averageScore }} 分</p>
        </div>
      </section>
      <div v-if="reviewRanking && reviewRanking.history && reviewRanking.history.length" class="history-strip">
        <span>个人历次成绩</span>
        <div>
          <button
            v-for="item in reviewRanking.history"
            :key="item.id"
            type="button"
            :class="{ current: item.current, best: item.best }">
            {{ item.score }}/{{ item.totalScore }}
            <small>{{ item.current ? '本次' : item.best ? '最好' : formatDateTime(item.submitTime).slice(5, 16) }}</small>
          </button>
        </div>
      </div>
      <div v-if="currentReviewQuestion" class="review-detail">
        <div class="question-meta">
          <el-tag :type="currentReviewQuestion.correct ? 'success' : 'danger'">{{ currentReviewQuestion.correct ? '正确' : '错题' }}</el-tag>
          <span class="muted">第 {{ reviewIndex + 1 }} / {{ reviewDetails.length }} 题</span>
        </div>
        <div class="question-title">
          <span>{{ reviewIndex + 1 }}.</span>
          <div class="rich-content" v-html="currentReviewQuestion.title" />
        </div>
        <div v-if="choiceOptions(currentReviewQuestion).length" class="review-options">
          <div v-for="option in choiceOptions(currentReviewQuestion)" :key="option.optionKey">
            {{ optionText(option) }}
          </div>
        </div>
        <div class="answer-compare">
          <div class="answer-box" :class="currentReviewQuestion.correct ? 'correct-answer' : 'wrong-answer'">
            <span>你的答案</span>
            <strong>{{ currentReviewQuestion.userAnswer || '未作答' }}</strong>
          </div>
          <div class="answer-box correct-answer">
            <span>正确答案</span>
            <strong>{{ currentReviewQuestion.correctAnswer }}</strong>
          </div>
        </div>
        <div class="analysis-box">
          <span>解析</span>
          <div class="rich-content" v-html="currentReviewQuestion.analysis || '暂无解析'" />
        </div>
        <div class="answer-actions">
          <el-button :disabled="reviewIndex === 0" @click="reviewIndex -= 1">上一题</el-button>
          <el-button
            v-if="!currentReviewQuestion.correct"
            :type="currentReviewQuestion.addedToWrongBook ? 'success' : 'warning'"
            :disabled="currentReviewQuestion.addedToWrongBook"
            @click="addReviewWrongToBook">
            {{ currentReviewQuestion.addedToWrongBook ? '已加入错题本' : '加入错题本' }}
          </el-button>
          <el-button :disabled="reviewIndex === reviewDetails.length - 1" type="primary" @click="reviewIndex += 1">下一题</el-button>
          <AiAnswerButton :question="currentReviewQuestionForAi" inline />
        </div>
        <div class="review-index-list">
          <button
            v-for="(item, index) in reviewDetails"
            :key="item.questionId"
            class="question-index"
            :class="{ active: index === reviewIndex, correct: item.correct, wrong: !item.correct }"
            @click="reviewIndex = index">
            {{ index + 1 }}
          </button>
        </div>
      </div>
      <el-empty v-else description="暂无答题明细" />
      <span slot="footer">
        <el-button @click="reviewVisible = false">关闭</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import AiAnswerButton from '../../components/AiAnswerButton.vue'
import { addWrongQuestion, clearExamRecords, deleteExamRecord, fetchAiScoreAnalysis, fetchExamReview, fetchStudentOverview } from '../../api'
import { ensureAiReady } from '../../utils/aiAccess'
import { formatDateTime } from '../../utils/date'

export default {
  components: { AiAnswerButton },
  data() {
    return {
      data: {},
      aiLoadingId: null,
      aiAnalysis: '',
      reviewVisible: false,
      reviewTitle: '考试复习',
      reviewDetails: [],
      reviewIndex: 0,
      reviewRanking: null
    }
  },
  computed: {
    aiEnabled() {
      const user = this.$store.state.user || {}
      return user.aiEnabled === 1 || user.aiEnabled === true
    },
    currentReviewQuestion() {
      return this.reviewDetails[this.reviewIndex]
    },
    currentReviewQuestionForAi() {
      return { id: this.currentReviewQuestion && this.currentReviewQuestion.questionId }
    }
  },
  async created() { this.data = await fetchStudentOverview() },
  methods: {
    async reload() {
      this.data = await fetchStudentOverview()
    },
    async analyzeScore(row) {
      if (!await ensureAiReady(this)) return
      this.aiLoadingId = row && row.id ? row.id : null
      try {
        const result = await fetchAiScoreAnalysis(row && row.id ? row.id : null)
        this.aiAnalysis = result.analysis
      } finally {
        this.aiLoadingId = null
      }
    },
    async openReview(row) {
      const result = await fetchExamReview(row.id)
      this.reviewTitle = `${result.paperName || row.paperName} - 考试复习`
      this.reviewDetails = (result.details || []).map(item => ({ ...item, addedToWrongBook: false }))
      this.reviewIndex = 0
      this.reviewRanking = result.ranking || row.ranking || null
      this.reviewVisible = true
    },
    async addReviewWrongToBook() {
      if (!this.currentReviewQuestion || !this.currentReviewQuestion.questionId) return
      await addWrongQuestion(this.currentReviewQuestion.questionId)
      this.$set(this.currentReviewQuestion, 'addedToWrongBook', true)
      this.$message.success('已加入错题本')
    },
    async deleteRecentExam(row) {
      await this.$confirm('确认清除这条考试记录吗？清除后对应的历史作答也会删除。', '清除确认', { type: 'warning' })
      await deleteExamRecord(row.id)
      await this.reload()
      this.$message.success('已清除考试记录')
    },
    async clearRecentExams() {
      await this.$confirm('确认一键清除所有最近考试记录吗？清除后对应的历史作答也会删除。', '清除确认', { type: 'warning' })
      await clearExamRecords()
      await this.reload()
      this.aiAnalysis = ''
      this.$message.success('已清空最近考试')
    },
    choiceOptions(question) {
      return question && question.options && question.options.length ? question.options : []
    },
    optionText(option) {
      return option.optionText ? `${option.optionKey}. ${option.optionText}` : option.optionKey
    },
    rankText(ranking) {
      if (!ranking || !ranking.currentRank) return '-'
      return `第 ${ranking.currentRank} / ${ranking.currentRankTotal} 名`
    },
    personalCompareText(ranking) {
      if (!ranking || !ranking.totalAttempts) return '-'
      const previous = ranking.previousScore === null || ranking.previousScore === undefined ? '无上次' : `上次 ${ranking.previousScore} 分`
      return `第 ${ranking.attemptNo} 次，${previous}`
    },
    formatDateTime
  }
}
</script>

<style scoped>
.panel-head {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.panel-head h3 {
  margin: 0;
}

.danger-link.el-button--text {
  color: #f56c6c;
}

.danger-link.el-button--text:hover,
.danger-link.el-button--text:focus {
  color: #dd3b3b;
}

.ai-score-panel {
  margin-top: 16px;
}

.ai-score-title {
  align-items: center;
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

.ai-score-title > span {
  align-items: center;
  background: #e7faf6;
  border: 1px solid #9de0d8;
  border-radius: 50%;
  color: #168a85;
  display: inline-flex;
  height: 40px;
  justify-content: center;
  width: 40px;
}

.ai-score-title h3 {
  margin: 0 0 4px;
}

.ai-score-content {
  background: linear-gradient(180deg, #ffffff 0%, #fbfdfd 100%);
  border: 1px solid #dceeea;
  border-radius: 8px;
  color: #2f3f52;
  line-height: 1.8;
  padding: 18px;
  white-space: pre-wrap;
}

.rank-panel {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 16px;
}

.rank-card {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbfd 100%);
  border: 1px solid #e1eaf2;
  border-radius: 8px;
  padding: 14px 16px;
}

.rank-card.primary {
  background: linear-gradient(135deg, #eefcf9 0%, #f7fbff 100%);
  border-color: #a9ded8;
}

.rank-card span {
  color: #7a8798;
  display: block;
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 8px;
}

.rank-card strong {
  color: #162033;
  display: block;
  font-size: 22px;
  margin-bottom: 6px;
}

.rank-card.primary strong {
  color: #168f8a;
}

.rank-card p {
  color: #68778c;
  line-height: 1.5;
  margin: 0;
}

.history-strip {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  margin: -4px 0 16px;
  padding: 12px 14px;
}

.history-strip > span {
  color: #7a8798;
  display: block;
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 10px;
}

.history-strip > div {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 2px;
}

.history-strip button {
  background: #f8fafc;
  border: 1px solid #dbe5ee;
  border-radius: 8px;
  color: #334155;
  flex: 0 0 auto;
  font-weight: 700;
  min-width: 86px;
  padding: 8px 10px;
}

.history-strip button.current {
  background: #e7faf6;
  border-color: #8bd8cf;
  color: #168f8a;
}

.history-strip button.best {
  background: #fff8e6;
  border-color: #f1c36d;
  color: #b77912;
}

.history-strip small {
  color: #7a8798;
  display: block;
  font-size: 12px;
  font-weight: 600;
  margin-top: 4px;
}

.review-detail {
  display: grid;
  gap: 14px;
}

.question-meta,
.answer-actions,
.review-index-list {
  align-items: center;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.question-title {
  display: flex;
  gap: 8px;
  font-size: 18px;
  font-weight: 700;
}

.review-options {
  color: #5f6f86;
  display: grid;
  gap: 8px;
}

.answer-compare {
  display: grid;
  gap: 14px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.answer-box,
.analysis-box {
  border: 1px solid #e8edf3;
  border-radius: 8px;
  padding: 14px;
}

.answer-box span,
.analysis-box span {
  color: #7a8798;
  display: block;
  margin-bottom: 8px;
}

.wrong-answer {
  background: #fff5f5;
  border-color: #ffd6d6;
}

.wrong-answer strong {
  color: #c53030;
}

.correct-answer {
  background: #f0fff8;
  border-color: #b7ebcf;
}

.correct-answer strong {
  color: #1f8f4d;
}

.analysis-box {
  background: #f8fafc;
}

.question-index {
  background: #fff;
  border: 1px solid #d8e0ea;
  border-radius: 6px;
  color: #334155;
  cursor: pointer;
  height: 38px;
  width: 38px;
}

.question-index.correct {
  background: #f0fff8;
  border-color: #b7ebcf;
  color: #1f8f4d;
}

.question-index.wrong {
  background: #fff5f5;
  border-color: #ffd6d6;
  color: #c53030;
}

.question-index.active {
  background: #1f8f8a;
  color: #fff;
}

.answer-actions .ai-entry {
  flex-basis: 100%;
  width: 100%;
}

@media (max-width: 720px) {
  .answer-compare,
  .rank-panel {
    grid-template-columns: 1fr;
  }
}
</style>
