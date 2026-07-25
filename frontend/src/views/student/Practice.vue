<template>
  <div class="page">
    <div class="toolbar">
      <h2 class="page-title">章节练习</h2>
      <div>
        <el-select v-model="filters.knowledgePointId" clearable placeholder="知识点" style="width:160px">
          <el-option v-for="item in knowledgePoints" :key="item.id" :label="item.name" :value="item.id" />
        </el-select>
        <el-button type="primary" @click="load">换一组</el-button>
      </div>
    </div>
    <div v-if="current" class="question-card">
      <el-progress :percentage="progress" />
      <div class="question-title">
        <span>{{ index + 1 }}.</span>
        <div class="rich-content" v-html="current.title" />
      </div>
      <el-radio-group v-if="current.type === 'SINGLE'" v-model="answer" class="option-list">
        <el-radio v-for="option in choiceOptions(current)" :key="option.optionKey" :label="option.optionKey">
          {{ optionText(option) }}
        </el-radio>
      </el-radio-group>
      <el-radio-group v-else-if="current.type === 'JUDGE'" v-model="answer">
        <el-radio label="正确">正确</el-radio>
        <el-radio label="错误">错误</el-radio>
      </el-radio-group>
      <el-checkbox-group v-else-if="current.type === 'MULTIPLE'" v-model="multiAnswer" class="option-list">
        <el-checkbox v-for="option in choiceOptions(current)" :key="option.optionKey" :label="option.optionKey">
          {{ optionText(option) }}
        </el-checkbox>
      </el-checkbox-group>
      <el-input
        v-else-if="current.type === 'FILL'"
        v-model="answer"
        clearable
        placeholder="请输入答案"
      />
      <el-input
        v-else-if="current.type === 'CALCULATION'"
        v-model="answer"
        type="textarea"
        :rows="5"
        placeholder="请输入最终计算结果"
      />
      <div v-else-if="current.type === 'DRAWING'" class="drawing-answer">
        <input ref="drawingFile" class="hidden-file" type="file" accept="image/*" @change="selectDrawing">
        <el-button icon="el-icon-picture-outline" @click="$refs.drawingFile.click()">上传作图答案</el-button>
        <el-button v-if="answer" type="text" @click="answer = ''">清除</el-button>
        <img v-if="answer" :src="answer" alt="作图答案预览">
        <p class="muted">支持 PNG、JPG，单张不超过 2MB；提交后需人工核对。</p>
      </div>
      <div class="answer-actions">
        <el-button type="primary" @click="submit">提交答案</el-button>
        <el-button @click="next">下一题</el-button>
      </div>
      <div v-if="result" class="answer-result" :class="{ correct: result.correct, manual: result.manualReview }">
        <strong>{{ result.manualReview ? '答案已提交，等待人工核对' : (result.correct ? '回答正确' : '回答错误') }}</strong>
        <div v-if="current.type === 'DRAWING'" class="reference-answer rich-content" v-html="result.correctAnswer" />
        <p v-else>正确答案：{{ result.correctAnswer }}</p>
        <div v-if="result.analysis" class="rich-content" v-html="result.analysis" />
      </div>
    </div>
    <el-empty v-else description="暂无题目" />
  </div>
</template>

<script>
import { fetchKnowledgePoints, fetchPracticeQuestions, submitPractice } from '../../api'
import { asList } from '../../utils/list'

export default {
  data() {
    return { filters: {}, knowledgePoints: [], questions: [], index: 0, answer: '', multiAnswer: [], result: null }
  },
  computed: {
    current() { return this.questions[this.index] },
    progress() { return this.questions.length ? Math.round((this.index + 1) * 100 / this.questions.length) : 0 },
    currentBankId() { return this.$store.state.currentBankId }
  },
  async created() {
    this.knowledgePoints = asList(await fetchKnowledgePoints())
    this.load()
  },
  watch: {
    currentBankId() {
      this.load()
    }
  },
  methods: {
    async load() {
      if (!this.currentBankId) {
        this.questions = []
        return
      }
      this.questions = await fetchPracticeQuestions({ ...this.filters, bankId: this.currentBankId })
      this.index = 0
      this.resetAnswer()
    },
    async submit() {
      const userAnswer = this.current.type === 'MULTIPLE' ? this.multiAnswer.join(',') : this.answer
      if (!userAnswer) {
        this.$message.warning('请先填写答案')
        return
      }
      this.result = await submitPractice({ questionId: this.current.id, userAnswer, durationSeconds: 20 })
    },
    next() {
      if (this.index < this.questions.length - 1) this.index += 1
      this.resetAnswer()
    },
    resetAnswer() {
      this.answer = ''
      this.multiAnswer = []
      this.result = null
    },
    choiceOptions(question) {
      if (question && question.options && question.options.length) {
        return question.options
      }
      return []
    },
    optionText(option) {
      return option.optionText ? `${option.optionKey}. ${option.optionText}` : option.optionKey
    },
    selectDrawing(event) {
      const file = event.target.files[0]
      event.target.value = ''
      if (!file) return
      if (!file.type.startsWith('image/')) {
        this.$message.error('请选择图片文件')
        return
      }
      if (file.size > 2 * 1024 * 1024) {
        this.$message.error('作图图片不能超过 2MB')
        return
      }
      const reader = new FileReader()
      reader.onload = () => { this.answer = reader.result }
      reader.readAsDataURL(file)
    }
  }
}
</script>

<style scoped>
.question-title {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  margin: 18px 0;
  font-size: 18px;
  font-weight: 700;
}
.answer-result {
  margin-top: 16px;
  padding: 14px;
  border: 1px solid #ffd6d6;
  border-radius: 8px;
  background: #fff5f5;
  color: #c53030;
}
.answer-result.correct {
  border-color: #b7ebcf;
  background: #f0fff8;
  color: #1f8f4d;
}
.answer-result.manual {
  border-color: #f5d18a;
  background: #fffaf0;
  color: #9a6700;
}
.answer-result p {
  margin: 8px 0;
}
.option-list {
  display: grid;
  gap: 12px;
  margin: 12px 0;
}
.hidden-file {
  display: none;
}
.drawing-answer {
  display: grid;
  justify-items: start;
  gap: 10px;
}
.drawing-answer img {
  max-width: 100%;
  max-height: 360px;
  border: 1px solid #dfe7ef;
  border-radius: 6px;
}
.option-list .el-radio,
.option-list .el-checkbox {
  line-height: 1.6;
  white-space: normal;
}
</style>
