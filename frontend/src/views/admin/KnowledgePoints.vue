<template>
  <div class="page">
    <div class="toolbar">
      <h2 class="page-title">知识点管理</h2>
      <div class="toolbar-actions">
        <el-button v-if="isAdmin" icon="el-icon-download" @click="exportExcel">导出 Excel</el-button>
        <el-button type="primary" icon="el-icon-plus" :disabled="!manageableBanks.length" @click="open()">新增知识点</el-button>
      </div>
    </div>
    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="名称">
        <el-input v-model="filters.name" clearable placeholder="输入知识点名称" @input="resetPage" />
      </el-form-item>
      <el-form-item label="说明">
        <el-input v-model="filters.description" clearable placeholder="输入说明关键词" @input="resetPage" />
      </el-form-item>
      <el-form-item label="题库">
        <el-select v-model="filters.bankId" filterable clearable placeholder="全部题库" @change="resetPage">
          <el-option v-for="bank in banks" :key="bank.id" :label="bank.name" :value="bank.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table class="panel" :data="list">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column label="题库" min-width="150">
        <template slot-scope="{ row }">{{ bankName(row.bankId) }}</template>
      </el-table-column>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="description" label="说明" />
      <el-table-column prop="sortOrder" label="排序" width="100" />
      <el-table-column label="操作" width="160">
        <template slot-scope="{ row }">
          <template v-if="canManageBank(row.bankId)">
            <el-button type="text" @click="open(row)">编辑</el-button>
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
    <el-dialog :visible.sync="visible" title="知识点">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="题库" prop="bankId">
          <el-select v-model="form.bankId" style="width:100%">
            <el-option v-for="bank in manageableBanks" :key="bank.id" :label="bank.name" :value="bank.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="说明"><el-input v-model="form.description" /></el-form-item>
        <el-form-item label="排序" prop="sortOrder"><el-input-number v-model="form.sortOrder" :min="0" /></el-form-item>
      </el-form>
      <span slot="footer"><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteKnowledgePoint, exportAdminModule, fetchKnowledgePoints, fetchQuestionBanks, saveKnowledgePoint } from '../../api'
import { asList, asPage } from '../../utils/list'
import { downloadBlob } from '../../utils/download'

export default {
  data() {
    return {
      list: [],
      total: 0,
      banks: [],
      visible: false,
      form: {},
      rules: {
        bankId: [{ required: true, message: '请选择题库', trigger: 'change' }],
        name: [
          { required: true, message: '请输入知识点名称', trigger: 'blur' },
          { min: 1, max: 64, message: '名称长度不能超过 64 个字符', trigger: 'blur' }
        ],
        sortOrder: [
          { required: true, message: '请输入排序', trigger: 'change' }
        ]
      },
      filters: { name: '', description: '', bankId: '' },
      page: { current: 1, size: 10 }
    }
  },
  computed: {
    isAdmin() {
      return this.$store.state.user && this.$store.state.user.roleCode === 'ADMIN'
    },
    manageableBanks() {
      return this.banks.filter(bank => this.isAdmin || bank.manageable)
    }
  },
  async created() {
    const [, banks] = await Promise.all([this.load(), fetchQuestionBanks()])
    this.banks = asList(banks)
  },
  methods: {
    async load() {
      const result = asPage(await fetchKnowledgePoints({ ...this.filters, current: this.page.current, size: this.page.size }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { name: '', description: '', bankId: '' }
      this.resetPage()
    },
    open(row = {}) {
      this.form = { parentId: 0, sortOrder: 1, bankId: this.filters.bankId || (this.manageableBanks[0] && this.manageableBanks[0].id), ...row }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    async save() {
      await this.$refs.formRef.validate()
      this.form.name = this.form.name.trim()
      await saveKnowledgePoint(this.form)
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除知识点「${row.name}」？如果该知识点下有题目或子知识点，系统会阻止删除。`, '删除确认')
      await deleteKnowledgePoint(row.id)
      this.$message.success('知识点已删除')
      this.load()
    },
    async exportExcel() {
      const response = await exportAdminModule('knowledge-points')
      downloadBlob(response, '知识点管理.xlsx')
    },
    canManageBank(bankId) {
      const bank = this.banks.find(item => item.id === bankId)
      return this.isAdmin || !!(bank && bank.manageable)
    },
    bankName(bankId) {
      const bank = this.banks.find(item => item.id === bankId)
      return bank ? bank.name : `题库#${bankId}`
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
</style>
