<template>
  <div class="page">
    <h2 class="page-title">智能推荐</h2>
    <div class="panel">
      <el-alert type="success" :closable="false" :title="data.reason || '正在根据你的练习记录推荐题目'" />
      <el-table style="margin-top:16px" :data="data.questions || []">
        <el-table-column label="推荐题目" min-width="260">
          <template slot-scope="{ row }">{{ plainText(row.title) }}</template>
        </el-table-column>
        <el-table-column label="题型" width="100">
          <template slot-scope="{ row }">{{ questionTypeText(row.type) }}</template>
        </el-table-column>
        <el-table-column label="难度" width="100">
          <template slot-scope="{ row }">{{ difficultyText(row.difficulty) }}</template>
        </el-table-column>
      </el-table>
      <el-button style="margin-top:16px" type="primary" @click="$router.push('/student/practice')">去练习</el-button>
    </div>
  </div>
</template>

<script>
import { fetchRecommendation } from '../../api'
import { difficultyText, questionTypeText } from '../../utils/dicts'

export default {
  data() { return { data: {} } },
  computed: {
    currentBankId() { return this.$store.state.currentBankId }
  },
  async created() { this.load() },
  watch: {
    currentBankId() { this.load() }
  },
  methods: {
    async load() {
      if (!this.currentBankId) {
        this.data = { reason: '请先开通并切换题库。', questions: [] }
        return
      }
      this.data = await fetchRecommendation({ bankId: this.currentBankId })
    },
    questionTypeText,
    difficultyText,
    plainText(html) {
      const div = document.createElement('div')
      div.innerHTML = html || ''
      const text = div.textContent || div.innerText || ''
      return text.length > 80 ? `${text.slice(0, 80)}...` : text
    }
  }
}
</script>
