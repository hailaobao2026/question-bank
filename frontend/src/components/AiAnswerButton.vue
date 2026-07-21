<template>
  <span v-if="enabled" class="ai-entry">
    <el-tooltip content="用 AI 辅助理解这道题" placement="top" :open-delay="300">
      <el-button class="ai-trigger" :loading="loading" @click="askAi">
        <i v-if="!loading" class="el-icon-magic-stick" />
        <span>{{ loading ? '思考中' : buttonText }}</span>
      </el-button>
    </el-tooltip>

    <div v-if="inline && answer" class="ai-inline-panel">
      <div class="ai-dialog-title">
        <span class="ai-title-icon"><i class="el-icon-magic-stick" /></span>
        <span>AI 解题思路</span>
      </div>
      <div class="ai-dialog-body">
        <div v-if="showQuestion" class="ai-question">
          <span>当前题目</span>
          <strong>{{ questionTitle }}</strong>
        </div>
        <div class="ai-answer">{{ answer }}</div>
      </div>
    </div>

    <el-dialog v-if="!inline" :visible.sync="visible" custom-class="ai-answer-dialog" width="720px">
      <span slot="title" class="ai-dialog-title">
        <span class="ai-title-icon"><i class="el-icon-magic-stick" /></span>
        <span>AI 解题思路</span>
      </span>
      <div class="ai-dialog-body">
        <div v-if="showQuestion" class="ai-question">
          <span>当前题目</span>
          <strong>{{ questionTitle }}</strong>
        </div>
        <div v-if="answer" class="ai-answer">{{ answer }}</div>
        <el-empty v-else description="暂无解答" />
      </div>
      <span slot="footer">
        <el-button @click="visible=false">关闭</el-button>
        <el-button type="primary" icon="el-icon-check" @click="visible=false">知道了</el-button>
      </span>
    </el-dialog>
  </span>
</template>

<script>
import { fetchAiQuestionAnswer } from '../api'
import { ensureAiReady } from '../utils/aiAccess'

export default {
  props: {
    question: {
      type: Object,
      required: true
    },
    inline: {
      type: Boolean,
      default: false
    },
    showQuestion: {
      type: Boolean,
      default: true
    }
  },
  data() {
    return { visible: false, loading: false, answer: '' }
  },
  computed: {
    enabled() {
      const user = this.$store.state.user || {}
      return user.aiEnabled === 1 || user.aiEnabled === true
    },
    buttonText() {
      return this.answer && this.inline ? '刷新 AI 解题思路' : 'AI 解题思路'
    },
    questionTitle() {
      const div = document.createElement('div')
      div.innerHTML = this.question && this.question.title ? this.question.title : ''
      const text = div.textContent || div.innerText || ''
      return text.length > 80 ? `${text.slice(0, 80)}...` : text || '这道题'
    }
  },
  methods: {
    async askAi() {
      if (!this.question || !this.question.id) return
      if (!await ensureAiReady(this)) return
      this.loading = true
      try {
        const result = await fetchAiQuestionAnswer(this.question.id)
        this.answer = result.answer
        if (!this.inline) {
          this.visible = true
        }
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.ai-entry {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 12px;
  vertical-align: middle;
}

.ai-trigger.el-button {
  align-items: center;
  background: linear-gradient(135deg, #f0fffb 0%, #eef6ff 100%);
  border: 1px solid #8bd8cf;
  border-radius: 999px;
  box-shadow: 0 8px 18px rgba(31, 143, 138, 0.12);
  color: #147a77;
  display: inline-flex;
  font-weight: 700;
  gap: 6px;
  height: 40px;
  letter-spacing: 0;
  padding: 0 18px;
  transition: all 0.18s ease;
}

.ai-trigger.el-button:hover,
.ai-trigger.el-button:focus {
  background: linear-gradient(135deg, #e5fbf5 0%, #e8f2ff 100%);
  border-color: #1f9a94;
  color: #0f6f6c;
  transform: translateY(-1px);
}

.ai-trigger.el-button:active {
  transform: translateY(0);
}

.ai-dialog-title {
  align-items: center;
  color: #1f2d3d;
  display: inline-flex;
  font-weight: 800;
  gap: 10px;
}

.ai-title-icon {
  align-items: center;
  background: #e7faf6;
  border: 1px solid #9de0d8;
  border-radius: 50%;
  color: #168a85;
  display: inline-flex;
  height: 34px;
  justify-content: center;
  width: 34px;
}

.ai-dialog-body {
  display: grid;
  gap: 14px;
}

.ai-question {
  background: #f7fbff;
  border: 1px solid #e4edf7;
  border-radius: 8px;
  display: grid;
  gap: 6px;
  padding: 12px 14px;
}

.ai-question span {
  color: #7a8798;
  font-size: 13px;
  font-weight: 700;
}

.ai-question strong {
  color: #243244;
  line-height: 1.6;
}

.ai-answer {
  background: linear-gradient(180deg, #ffffff 0%, #fbfdfd 100%);
  border: 1px solid #dceeea;
  border-radius: 8px;
  color: #2f3f52;
  line-height: 1.8;
  max-height: 520px;
  overflow: auto;
  padding: 18px;
  white-space: pre-wrap;
}

.ai-inline-panel {
  background: #ffffff;
  border: 1px solid #dceeea;
  border-radius: 10px;
  box-shadow: 0 10px 24px rgba(31, 143, 138, 0.08);
  display: grid;
  gap: 14px;
  padding: 16px;
  width: 100%;
}

/deep/ .ai-answer-dialog .el-dialog__body {
  padding-top: 14px;
}

@media (max-width: 720px) {
  .ai-trigger.el-button {
    height: 38px;
    padding: 0 14px;
  }
}
</style>
