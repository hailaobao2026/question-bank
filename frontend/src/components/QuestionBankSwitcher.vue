<template>
  <div class="bank-switcher">
    <el-button class="bank-entry" icon="el-icon-folder-opened" @click="visible = true">
      {{ currentName }}
      <i class="el-icon-arrow-down" />
    </el-button>
    <el-dialog
      :visible.sync="visible"
      title="切换题库"
      width="560px"
      custom-class="bank-switch-dialog"
      append-to-body>
      <el-tabs v-model="tab">
        <el-tab-pane label="相关题库" name="all" />
        <el-tab-pane label="我已开通" name="opened" />
      </el-tabs>
      <div class="bank-list">
        <button
          v-for="bank in visibleBanks"
          :key="bank.id"
          class="bank-pill"
          :class="{ active: currentBankId === bank.id, locked: !bank.authorized }"
          @click="selectBank(bank)">
          <span>{{ bank.name }}</span>
          <i v-if="!bank.authorized" class="el-icon-lock" />
          <i v-else-if="currentBankId === bank.id" class="el-icon-check" />
        </button>
        <el-empty v-if="!visibleBanks.length" description="暂无题库" />
      </div>
      <el-alert
        v-if="tab === 'all'"
        type="info"
        :closable="false"
        title="带锁的题库需要管理员授权后才能查看题目和试卷。"
      />
    </el-dialog>
  </div>
</template>

<script>
import { fetchQuestionBanks } from '../api'
import { asList } from '../utils/list'

export default {
  data() {
    return {
      visible: false,
      tab: 'all',
      banks: []
    }
  },
  computed: {
    currentBankId() {
      return this.$store.state.currentBankId
    },
    currentName() {
      const bank = this.banks.find(item => item.id === this.currentBankId) || this.$store.state.currentBank
      return bank ? bank.name : '切换题库'
    },
    visibleBanks() {
      return this.tab === 'opened' ? this.banks.filter(item => item.authorized) : this.banks
    }
  },
  async created() {
    await this.load()
  },
  methods: {
    async load() {
      this.banks = asList(await fetchQuestionBanks())
      const current = this.banks.find(item => item.id === this.currentBankId && item.authorized)
      const first = this.banks.find(item => item.authorized)
      if (!current && first) {
        this.$store.commit('setCurrentBank', first)
        this.$emit('change', first)
      } else if (current) {
        this.$store.commit('setCurrentBank', current)
      }
    },
    selectBank(bank) {
      if (!bank.authorized) {
        this.$message.warning('该题库暂未开通，请联系管理员授权')
        return
      }
      this.$store.commit('setCurrentBank', bank)
      this.visible = false
      this.$emit('change', bank)
      this.$router.go(0)
    }
  }
}
</script>

<style scoped>
.bank-entry {
  background: #f7fbfb;
  border-color: #cfe6e4;
  border-radius: 999px;
  color: #168f8a;
  font-weight: 700;
  padding: 10px 14px;
}
.bank-list {
  display: grid;
  gap: 14px;
  margin: 12px 0 16px;
}
.bank-pill {
  align-items: center;
  background: #f7fafc;
  border: 1px solid #e1e8f0;
  border-radius: 12px;
  color: #263445;
  cursor: pointer;
  display: flex;
  font-size: 16px;
  font-weight: 700;
  justify-content: center;
  min-height: 54px;
  padding: 0 22px;
  position: relative;
  transition: all 0.2s ease;
}
.bank-pill:hover {
  border-color: #b9ddd9;
  transform: translateY(-1px);
}
.bank-pill i {
  position: absolute;
  right: 22px;
}
.bank-pill.active {
  background: #e9f7f5;
  border-color: #81d2cc;
  color: #168f8a;
}
.bank-pill.locked {
  color: #9aa3ad;
  cursor: not-allowed;
}
.bank-pill.locked i {
  color: #ff9800;
}
</style>

<style>
.bank-switch-dialog {
  background: #ffffff;
  border: 1px solid #dfe8f2;
  border-radius: 14px;
  box-shadow: 0 24px 70px rgba(28, 43, 65, 0.20);
}

.bank-switch-dialog .el-dialog__header,
.bank-switch-dialog .el-dialog__body {
  background: #ffffff;
}

.bank-switch-dialog .el-tabs__nav-wrap::after {
  background-color: #edf2f7;
}
</style>
