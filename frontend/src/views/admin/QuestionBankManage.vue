<template>
  <div class="page">
    <div class="toolbar">
      <h2 class="page-title">题库管理</h2>
      <el-button v-if="canCreate" type="primary" icon="el-icon-plus" @click="open()">新增题库</el-button>
    </div>
    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="题库名称">
        <el-input
          v-model="filters.name"
          clearable
          placeholder="输入题库名称"
          @input="resetPage"
        />
      </el-form-item>
      <el-form-item v-if="isSuperAdmin" label="所属租户">
        <el-select
          v-model="filters.tenantId"
          clearable
          filterable
          placeholder="全部租户"
          @change="resetPage"
        >
          <el-option v-for="tenant in tenants" :key="tenant.id" :label="tenant.name" :value="tenant.id" />
        </el-select>
      </el-form-item>
      <el-form-item v-if="isSuperAdmin" label="创建人">
        <el-select
          v-model="filters.ownerUserId"
          clearable
          filterable
          placeholder="全部创建人"
          @change="resetPage"
        >
          <el-option
            v-for="owner in ownerOptions"
            :key="owner.id"
            :label="owner.name"
            :value="owner.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table class="panel" :data="list">
      <el-table-column prop="name" label="题库名称" min-width="180" />
      <el-table-column prop="tenantName" label="所属租户" min-width="150" />
      <el-table-column prop="ownerName" label="创建人" min-width="120" />
      <el-table-column prop="description" label="说明" min-width="260" />
      <el-table-column prop="sortOrder" label="排序" width="90" />
      <el-table-column label="状态" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template slot-scope="{ row }">
          <template v-if="canManage(row)">
            <el-button type="text" @click="open(row)">编辑</el-button>
            <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
          </template>
          <el-tag v-else size="mini" type="info">只读授权</el-tag>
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

    <el-dialog :visible.sync="visible" :title="form.id ? '编辑题库' : '新增题库'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item v-if="isSuperAdmin && !form.id" label="所属租户" prop="tenantId">
          <el-select v-model="form.tenantId" filterable style="width:100%" placeholder="请选择租户">
            <el-option v-for="tenant in tenants" :key="tenant.id" :label="tenant.name" :value="tenant.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="题库名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="说明"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="form.sortOrder" :min="0" /></el-form-item>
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
import { deleteQuestionBank, fetchQuestionBanks, fetchTenantOptions, saveQuestionBank } from '../../api'
import { asList, asPage } from '../../utils/list'

export default {
  data() {
    return {
      list: [],
      ownerSource: [],
      total: 0,
      tenants: [],
      visible: false,
      form: {},
      filters: {
        name: '',
        tenantId: null,
        ownerUserId: null
      },
      page: {
        current: 1,
        size: 10
      },
      rules: {
        tenantId: [{ required: true, message: '请选择所属租户', trigger: 'change' }],
        name: [
          { required: true, message: '请输入题库名称', trigger: 'blur' },
          { max: 128, message: '题库名称不能超过 128 个字符', trigger: 'blur' }
        ]
      }
    }
  },
  computed: {
    isSuperAdmin() {
      return this.$store.state.user && this.$store.state.user.roleCode === 'ADMIN'
    },
    canCreate() {
      const user = this.$store.state.user || {}
      return user.roleCode === 'ADMIN' || (user.permissionCodes || []).includes('QUESTION_BANK')
    },
    ownerOptions() {
      const owners = new Map()
      this.ownerSource.forEach(bank => {
        if (bank.ownerUserId == null) return
        const name = (bank.ownerName || '').trim() || `用户 ${bank.ownerUserId}`
        if (!owners.has(bank.ownerUserId)) {
          owners.set(bank.ownerUserId, { id: bank.ownerUserId, name })
        }
      })
      return Array.from(owners.values()).sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
    }
  },
  async created() {
    await Promise.all([this.load(), this.loadTenants(), this.loadOwnerOptions()])
  },
  methods: {
    async load() {
      const result = asPage(await fetchQuestionBanks({ ...this.filters, current: this.page.current, size: this.page.size }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
    },
    async loadOwnerOptions() {
      this.ownerSource = this.isSuperAdmin ? asList(await fetchQuestionBanks()) : []
    },
    async loadTenants() { this.tenants = await fetchTenantOptions() },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { name: '', tenantId: null, ownerUserId: null }
      this.resetPage()
    },
    canManage(row) {
      return this.isSuperAdmin || row.manageable === true
    },
    open(row = {}) {
      const user = this.$store.state.user || {}
      this.form = { status: 1, sortOrder: 0, tenantId: user.tenantId, ...row }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    async save() {
      await this.$refs.formRef.validate()
      this.form.name = this.form.name.trim()
      await saveQuestionBank(this.form)
      this.$message.success('题库已保存')
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除题库「${row.name}」？删除后授权关系会同步清除。`, '删除确认')
      await deleteQuestionBank(row.id)
      this.$message.success('题库已删除')
      this.load()
    }
  }
}
</script>

<style scoped>
.danger-text {
  color: #f56c6c;
}
</style>
