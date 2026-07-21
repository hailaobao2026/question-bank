<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">租户管理</h2>
        <p class="muted">租户用于隔离机构数据；跨租户题库访问仍需单独授权。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="open()">新增租户</el-button>
    </div>

    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="租户编码">
        <el-input v-model="filters.code" clearable placeholder="输入租户编码" @input="resetPage" />
      </el-form-item>
      <el-form-item label="租户名称">
        <el-input v-model="filters.name" clearable placeholder="输入租户名称" @input="resetPage" />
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
      <el-table-column prop="code" label="租户编码" min-width="160" />
      <el-table-column prop="name" label="租户名称" min-width="220" />
      <el-table-column label="状态" width="110">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template slot-scope="{ row }">
          <el-button type="text" @click="open(row)">编辑</el-button>
          <el-button type="text" class="danger-text" :disabled="row.id === 1" @click="remove(row)">删除</el-button>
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

    <el-dialog :visible.sync="visible" :title="form.id ? '编辑租户' : '新增租户'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item v-if="!form.id" label="编码方式">
          <el-radio-group v-model="codeMode" size="medium" @change="handleCodeModeChange">
            <el-radio-button label="CUSTOM">自定义编码</el-radio-button>
            <el-radio-button label="AUTO">自动生成</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="form.id || codeMode === 'CUSTOM'" label="租户编码" prop="code">
          <el-input v-model.trim="form.code" :disabled="form.id === 1" placeholder="例如 SCHOOL_A" />
          <div class="field-help">自定义编码会按输入内容保存，并统一转换为大写。</div>
        </el-form-item>
        <el-form-item v-else label="租户编码">
          <el-input value="保存后由系统生成" disabled />
          <div class="field-help">系统将生成唯一编码，不会覆盖用户自定义的编码。</div>
        </el-form-item>
        <el-form-item label="租户名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入机构或团队名称" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="启用" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="visible=false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteTenant, fetchTenants, saveTenant } from '../../api'

export default {
  data() {
    return {
      list: [],
      total: 0,
      visible: false,
      form: {},
      codeMode: 'CUSTOM',
      filters: {
        code: '',
        name: '',
        status: ''
      },
      page: {
        current: 1,
        size: 10
      },
      rules: {
        code: [
          { validator: (rule, value, callback) => {
            if ((this.form.id || this.codeMode === 'CUSTOM') && !(value || '').trim()) {
              callback(new Error('请输入租户编码'))
              return
            }
            callback()
          }, trigger: 'blur' },
          { pattern: /^[A-Za-z][A-Za-z0-9_]*$/, message: '编码只能包含英文、数字和下划线，且以英文开头', trigger: 'blur' }
        ],
        name: [{ required: true, message: '请输入租户名称', trigger: 'blur' }]
      }
    }
  },
  created() { this.load() },
  methods: {
    async load() {
      const result = await fetchTenants({ ...this.filters, current: this.page.current, size: this.page.size })
      this.list = result.records || []
      this.total = result.total || 0
      this.page.current = result.current || 1
    },
    open(row = {}) {
      this.form = { status: 1, ...row }
      this.codeMode = 'CUSTOM'
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    handleCodeModeChange(mode) {
      if (mode === 'AUTO') {
        this.$set(this.form, 'code', '')
      }
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate('code'))
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { code: '', name: '', status: '' }
      this.resetPage()
    },
    async save() {
      await this.$refs.formRef.validate()
      const payload = {
        ...this.form,
        code: !this.form.id && this.codeMode === 'AUTO' ? '' : this.form.code
      }
      await saveTenant(payload)
      this.$message.success('租户已保存')
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除租户「${row.name}」？`, '删除确认')
      await deleteTenant(row.id)
      this.$message.success('租户已删除')
      this.load()
    }
  }
}
</script>

<style scoped>
.danger-text { color: #f56c6c; }
</style>
