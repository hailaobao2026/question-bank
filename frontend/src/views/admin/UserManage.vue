<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">用户管理</h2>
        <p v-if="!canWrite" class="muted">当前账号对用户管理为只读权限。</p>
      </div>
      <div class="toolbar-actions">
        <el-button v-if="canWrite" icon="el-icon-download" @click="exportExcel">导出 Excel</el-button>
        <el-button v-if="canWrite" type="primary" icon="el-icon-plus" @click="open()">新增用户</el-button>
      </div>
    </div>
    <el-form class="filter-panel filter-panel--single-line" :inline="true" :model="filters">
      <el-form-item label="用户名">
        <el-input v-model="filters.username" clearable placeholder="输入用户名" @input="resetPage" />
      </el-form-item>
      <el-form-item label="姓名">
        <el-input v-model="filters.realName" clearable placeholder="输入姓名" @input="resetPage" />
      </el-form-item>
      <el-form-item label="身份">
        <el-select v-model="filters.roleCode" clearable placeholder="全部身份" @change="resetPage">
          <el-option v-for="role in roles" :key="role.code" :label="role.name" :value="role.code" />
        </el-select>
      </el-form-item>
      <el-form-item v-if="isSuperAdmin" label="租户">
        <el-select v-model="filters.tenantId" clearable placeholder="全部租户" @change="resetPage">
          <el-option v-for="tenant in tenants" :key="tenant.id" :label="tenant.name" :value="tenant.id" />
        </el-select>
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
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="realName" label="姓名" />
      <el-table-column prop="tenantName" label="所属租户" min-width="140" />
      <el-table-column prop="roleCode" label="身份" width="120">
        <template slot-scope="{ row }">
          <el-tag :type="roleTagType(row.roleCode)">{{ roleText(row.roleCode) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="AI解答" width="145">
        <template slot-scope="{ row }">
          <el-tag :type="row.aiEnabled === 1 ? 'success' : 'info'">
            {{ aiModeText(row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="授权题库" min-width="160">
        <template slot-scope="{ row }">{{ bankNames(row.bankIds) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="220">
        <template slot-scope="{ row }">
          <template v-if="canWrite">
            <el-tooltip :disabled="!isCurrentUser(row)" content="不能编辑当前登录账号，请通过个人菜单维护个人信息" placement="top">
              <span>
                <el-button type="text" :disabled="isCurrentUser(row)" @click="open(row)">编辑</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :disabled="!isCurrentUser(row)" content="请通过个人菜单修改自己的密码" placement="top">
              <span>
                <el-button type="text" :disabled="isCurrentUser(row)" @click="openReset(row)">重置密码</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :disabled="!isCurrentUser(row)" content="不能删除当前登录账号" placement="top">
              <span>
                <el-button type="text" class="danger-text" :disabled="isDefaultAdmin(row) || isCurrentUser(row)" @click="remove(row)">删除</el-button>
              </span>
            </el-tooltip>
          </template>
          <span v-else class="muted">只读</span>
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
    <el-dialog :close-on-click-modal="false" :visible.sync="visible" :title="form.id ? '编辑用户' : '新增用户'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="用户名" prop="username"><el-input v-model="form.username" :disabled="!!form.id" /></el-form-item>
        <el-form-item v-if="!form.id" label="初始密码" prop="password">
          <el-input v-model="form.password" type="password" show-password />
          <p class="field-help">至少 12 位，并同时包含大写字母、小写字母、数字和特殊字符。</p>
        </el-form-item>
        <el-form-item label="姓名" prop="realName"><el-input v-model="form.realName" /></el-form-item>
        <el-form-item label="身份" prop="roleCode">
          <el-select v-model="form.roleCode" style="width:100%">
            <el-option v-for="role in roles" :key="role.code" :label="role.name" :value="role.code" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="isSuperAdmin" label="所属租户" prop="tenantId">
          <el-select v-model="form.tenantId" filterable style="width:100%" placeholder="请选择租户">
            <el-option v-for="tenant in tenants" :key="tenant.id" :label="tenant.name" :value="tenant.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="启用" inactive-text="停用" />
        </el-form-item>
        <el-form-item label="AI解答">
          <el-switch v-model="form.aiEnabled" :active-value="1" :inactive-value="0" active-text="授权" inactive-text="关闭" />
        </el-form-item>
        <el-form-item v-if="form.aiEnabled === 1" label="Token来源">
          <el-radio-group v-model="form.aiUsePersonalToken">
            <el-radio-button v-if="canGrantSystemToken" :label="0">系统 Token</el-radio-button>
            <el-radio-button :label="1">个人 Token</el-radio-button>
          </el-radio-group>
          <p class="field-help">
            {{ form.aiUsePersonalToken === 1
              ? '用户必须在个人菜单中配置 DeepSeek Token，系统不会回退使用公共额度。'
              : 'AI 调用使用后端配置的系统 DeepSeek Token。' }}
          </p>
        </el-form-item>
        <el-form-item :label="form.roleCode === 'STUDENT' ? '可用题库' : '只读题库'">
          <el-select v-model="form.viewBankIds" multiple filterable placeholder="可查看但不能维护" style="width:100%">
            <el-option v-for="bank in banks" :key="bank.id" :label="bank.name" :value="bank.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.roleCode !== 'STUDENT'" label="管理题库">
          <el-select v-model="form.manageBankIds" multiple filterable placeholder="可维护题目、知识点和试卷" style="width:100%">
            <el-option v-for="bank in banks" :key="bank.id" :label="bank.name" :value="bank.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <span slot="footer"><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></span>
    </el-dialog>
    <el-dialog :close-on-click-modal="false" :visible.sync="resetVisible" title="重置密码" width="420px">
      <el-form label-width="90px">
        <el-form-item label="用户"><el-input :value="resetTarget && resetTarget.username" disabled /></el-form-item>
        <el-alert title="系统将生成一次性随机强密码。密码只显示一次，请通过安全渠道交付给用户。" type="warning" :closable="false" show-icon />
      </el-form>
      <span slot="footer"><el-button @click="resetVisible=false">取消</el-button><el-button type="primary" @click="resetPassword">生成并重置</el-button></span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteUser, exportAdminModule, fetchAiTokenStatus, fetchMyPermissions, fetchQuestionBanks, fetchRoleOptions, fetchTenantOptions, fetchUsers, resetUserPassword, saveUser } from '../../api'
import { asList, asPage } from '../../utils/list'
import { downloadBlob } from '../../utils/download'

export default {
  data() {
    return {
      list: [],
      total: 0,
      banks: [],
      tenants: [],
      roles: [],
      visible: false,
      resetVisible: false,
      resetTarget: null,
      form: {},
      rules: {
        username: [
          { required: true, message: '请输入用户名', trigger: 'blur' },
          { min: 3, max: 64, message: '用户名长度为 3-64 个字符', trigger: 'blur' }
        ],
        password: [
          { required: true, message: '请输入初始密码', trigger: 'blur' },
          { min: 12, max: 128, message: '密码长度为 12-128 个字符', trigger: 'blur' }
        ],
        realName: [
          { required: true, message: '请输入姓名', trigger: 'blur' },
          { max: 64, message: '姓名长度不能超过 64 个字符', trigger: 'blur' }
        ],
        roleCode: [
          { required: true, message: '请选择身份', trigger: 'change' }
        ],
        tenantId: [{ required: true, message: '请选择所属租户', trigger: 'change' }]
      },
      filters: { username: '', realName: '', roleCode: '', tenantId: '', status: '' },
      page: { current: 1, size: 10 }
    }
  },
  computed: {
    canWrite() {
      const user = this.$store.state.user || {}
      return user.roleCode === 'ADMIN' || (user.permissionCodes || []).includes('USER_WRITE')
    },
    isSuperAdmin() {
      return this.$store.state.user && this.$store.state.user.roleCode === 'ADMIN'
    },
    canGrantSystemToken() {
      const user = this.$store.state.user || {}
      return this.isSuperAdmin || (user.aiEnabled === 1 && user.aiUsePersonalToken !== 1)
    }
  },
  async created() { await Promise.all([this.loadPermissions(), this.loadAiTokenStatus(), this.load(), this.loadBanks(), this.loadRoles(), this.loadTenants()]) },
  methods: {
    async loadPermissions() {
      const result = await fetchMyPermissions()
      this.$store.commit('updateUser', { permissionCodes: result.codes || [] })
    },
    async loadAiTokenStatus() {
      const status = await fetchAiTokenStatus()
      this.$store.commit('updateUser', {
        aiEnabled: status.aiEnabled ? 1 : 0,
        aiUsePersonalToken: status.personalMode ? 1 : 0
      })
    },
    async load() {
      const result = asPage(await fetchUsers({ ...this.filters, current: this.page.current, size: this.page.size }))
      this.list = result.records
      this.total = result.total
      this.page.current = result.current
    },
    async loadBanks() { this.banks = asList(await fetchQuestionBanks()) },
    async loadRoles() { this.roles = await fetchRoleOptions() },
    async loadTenants() { this.tenants = await fetchTenantOptions() },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { username: '', realName: '', roleCode: '', tenantId: '', status: '' }
      this.resetPage()
    },
    open(row = {}) {
      const viewBankIds = (row.bankAccesses || []).filter(item => item.accessType !== 'MANAGE').map(item => item.bankId)
      const manageBankIds = (row.bankAccesses || []).filter(item => item.accessType === 'MANAGE').map(item => item.bankId)
      const currentUser = this.$store.state.user || {}
      this.form = {
        roleCode: 'STUDENT',
        tenantId: currentUser.tenantId,
        status: 1,
        aiEnabled: 0,
        aiUsePersonalToken: this.canGrantSystemToken ? 0 : 1,
        viewBankIds: [],
        manageBankIds: [],
        ...row,
        viewBankIds,
        manageBankIds,
        password: ''
      }
      if (!this.canGrantSystemToken) this.form.aiUsePersonalToken = 1
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    async save() {
      await this.$refs.formRef.validate()
      this.form.username = this.form.username.trim()
      this.form.realName = this.form.realName.trim()
      const accesses = (this.form.viewBankIds || []).map(bankId => ({ bankId, accessType: 'VIEW' }))
      if (this.form.roleCode !== 'STUDENT') {
        const manageBankIds = this.form.manageBankIds || []
        manageBankIds.forEach(bankId => {
          const oldIndex = accesses.findIndex(item => item.bankId === bankId)
          if (oldIndex >= 0) accesses.splice(oldIndex, 1)
          accesses.push({ bankId, accessType: 'MANAGE' })
        })
      }
      this.form.bankAccesses = accesses
      if (this.form.aiEnabled !== 1) this.form.aiUsePersonalToken = 0
      else if (!this.canGrantSystemToken) this.form.aiUsePersonalToken = 1
      this.form.bankIds = accesses.map(item => item.bankId)
      await saveUser(this.form)
      this.$message.success('用户已保存')
      this.visible = false
      this.load()
    },
    openReset(row) {
      this.resetTarget = row
      this.resetVisible = true
    },
    async resetPassword() {
      const result = await resetUserPassword(this.resetTarget.id)
      this.resetVisible = false
      await this.$alert(`账号：${this.resetTarget.username}\n临时密码：${result.password}\n\n该密码只显示一次，请立即保存。`, '密码已重置', {
        confirmButtonText: '我已保存',
        type: 'success'
      })
    },
    async remove(row) {
      await this.$confirm(`确认删除用户 ${row.username}？`, '删除确认')
      await deleteUser(row.id)
      this.$message.success('用户已删除')
      this.load()
    },
    isDefaultAdmin(row) {
      return (row.username || '').toLowerCase() === 'admin'
    },
    isCurrentUser(row) {
      const user = this.$store.state.user || {}
      return Number(row.id) === Number(user.userId)
    },
    async exportExcel() {
      const response = await exportAdminModule('users')
      downloadBlob(response, '用户管理.xlsx')
    },
    roleText(role) {
      const item = this.roles.find(roleItem => roleItem.code === role)
      if (item) return item.name
      const map = { ADMIN: '超级管理员', MANAGER: '授权管理员', STUDENT: '考生' }
      return map[role] || role
    },
    roleTagType(role) {
      const map = { ADMIN: 'danger', MANAGER: 'warning', STUDENT: 'success' }
      return map[role] || 'info'
    },
    aiModeText(row) {
      if (row.aiEnabled !== 1) return '未授权'
      if (row.aiUsePersonalToken !== 1) return '系统 Token'
      return row.aiTokenConfigured ? '个人 Token 已配置' : '个人 Token 待配置'
    },
    bankNames(bankIds = []) {
      if (!bankIds.length) return '未授权'
      const names = bankIds.map(id => {
        const bank = this.banks.find(item => item.id === id)
        return bank ? bank.name : `题库#${id}`
      })
      return names.join('、')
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
.field-help {
  color: #8a94a6;
  font-size: 12px;
  line-height: 1.6;
  margin: 7px 0 0;
}
</style>
