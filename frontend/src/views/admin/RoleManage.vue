<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">角色管理</h2>
        <p class="muted">创建角色，并给角色分配可访问的菜单和按钮权限。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="open()">新增角色</el-button>
    </div>
    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="角色编码">
        <el-input v-model="filters.code" clearable placeholder="输入角色编码" @input="resetPage" />
      </el-form-item>
      <el-form-item label="角色名称">
        <el-input v-model="filters.name" clearable placeholder="输入角色名称" @input="resetPage" />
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
      <el-table-column prop="code" label="角色编码" width="150" />
      <el-table-column prop="name" label="角色名称" width="160" />
      <el-table-column prop="description" label="说明" min-width="180" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="菜单权限" min-width="300">
        <template slot-scope="{ row }">
          <el-tag
            v-for="id in row.menuIds"
            :key="id"
            class="tag-gap"
            size="mini"
            :type="menuType(id) === 'STUDENT' ? 'success' : ''">
            {{ menuName(id) }}
          </el-tag>
          <span v-if="!row.menuIds || !row.menuIds.length" class="muted">未授权</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170">
        <template slot-scope="{ row }">
          <el-button type="text" @click="open(row)">编辑授权</el-button>
          <el-button type="text" class="danger-text" :disabled="isDefaultAdminRole(row)" @click="remove(row)">删除</el-button>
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
    <el-dialog :visible.sync="visible" :title="form.id ? '编辑角色' : '新增角色'" width="680px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="角色编码" prop="code"><el-input v-model="form.code" :disabled="!!form.id" placeholder="如 TEACHER_MANAGER" /></el-form-item>
        <el-form-item label="角色名称" prop="name"><el-input v-model="form.name" placeholder="请输入角色名称" /></el-form-item>
        <el-form-item label="说明"><el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入角色说明" /></el-form-item>
        <el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="启用" inactive-text="停用" /></el-form-item>
        <el-form-item label="菜单授权">
          <div class="menu-auth-tools">
            <el-checkbox v-model="treeExpand" @change="refreshTree">展开/折叠</el-checkbox>
            <span class="muted">菜单与按钮独立授权，勾选页面不会自动授予维护按钮。</span>
          </div>
          <el-tabs v-model="activeMenuType" class="menu-auth-tabs">
            <el-tab-pane label="管理端菜单" name="ADMIN">
              <el-tree
                ref="adminMenuTree"
                class="menu-auth-tree"
                :data="adminMenuTree"
                node-key="id"
                show-checkbox
                :default-expand-all="treeExpand"
                :check-strictly="true"
                :props="{ label: 'name', children: 'children' }" />
            </el-tab-pane>
            <el-tab-pane label="用户端菜单" name="STUDENT">
              <el-tree
                ref="studentMenuTree"
                class="menu-auth-tree"
                :data="studentMenuTree"
                node-key="id"
                show-checkbox
                :default-expand-all="treeExpand"
                :check-strictly="true"
                :props="{ label: 'name', children: 'children' }" />
            </el-tab-pane>
          </el-tabs>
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
import { deleteRole, fetchMenus, fetchRoles, saveRole } from '../../api'

export default {
  data() {
    return {
      list: [],
      total: 0,
      menus: [],
      activeMenuType: 'ADMIN',
      treeExpand: true,
      visible: false,
      form: {},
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
          { required: true, message: '请输入角色编码', trigger: 'blur' },
          { pattern: /^[A-Z_]{2,32}$/, message: '只能输入大写字母和下划线', trigger: 'blur' }
        ],
        name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }]
      }
    }
  },
  computed: {
    adminMenuTree() {
      return this.buildTree(this.menus.filter(item => item.menuType === 'ADMIN'))
    },
    studentMenuTree() {
      return this.buildTree(this.menus.filter(item => item.menuType === 'STUDENT'))
    }
  },
  async created() {
    await Promise.all([this.load(), this.loadMenus()])
  },
  methods: {
    async load() {
      const result = await fetchRoles({ ...this.filters, current: this.page.current, size: this.page.size })
      this.list = result.records || []
      this.total = result.total || 0
      this.page.current = result.current || 1
    },
    async loadMenus() {
      this.menus = await fetchMenus()
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { code: '', name: '', status: '' }
      this.resetPage()
    },
    open(row = {}) {
      this.form = {
        status: 1,
        menuIds: [],
        ...row,
        menuIds: row.menuIds ? [...row.menuIds] : []
      }
      this.activeMenuType = 'ADMIN'
      this.visible = true
      this.$nextTick(() => {
        if (this.$refs.formRef) this.$refs.formRef.clearValidate()
        this.setTreeCheckedKeys(this.form.menuIds || [])
      })
    },
    async save() {
      await this.$refs.formRef.validate()
      const adminChecked = this.getTreeKeys(this.$refs.adminMenuTree)
      const studentChecked = this.getTreeKeys(this.$refs.studentMenuTree)
      const checked = adminChecked.checked.concat(studentChecked.checked)
      const halfChecked = adminChecked.halfChecked.concat(studentChecked.halfChecked)
      this.form.menuIds = Array.from(new Set(checked.concat(halfChecked)))
      await saveRole(this.form)
      this.$message.success('角色已保存')
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除角色 ${row.name}？`, '删除确认')
      await deleteRole(row.id)
      this.$message.success('角色已删除')
      this.load()
    },
    isDefaultAdminRole(row) {
      return row.code === 'ADMIN'
    },
    menuName(id) {
      const item = this.menus.find(menu => menu.id === id)
      return item ? item.name : id
    },
    menuType(id) {
      const item = this.menus.find(menu => menu.id === id)
      return item ? item.menuType : ''
    },
    getTreeKeys(tree) {
      return {
        checked: tree ? tree.getCheckedKeys() : [],
        halfChecked: tree ? tree.getHalfCheckedKeys() : []
      }
    },
    setTreeCheckedKeys(ids) {
      if (this.$refs.adminMenuTree) this.$refs.adminMenuTree.setCheckedKeys(ids)
      if (this.$refs.studentMenuTree) this.$refs.studentMenuTree.setCheckedKeys(ids)
    },
    buildTree(list) {
      const map = {}
      const roots = []
      list.forEach(item => {
        map[item.id] = { ...item, children: [] }
      })
      list.forEach(item => {
        const node = map[item.id]
        if (item.parentId && map[item.parentId]) {
          map[item.parentId].children.push(node)
        } else {
          roots.push(node)
        }
      })
      return roots
    },
    refreshTree() {
      const adminChecked = this.getTreeKeys(this.$refs.adminMenuTree)
      const studentChecked = this.getTreeKeys(this.$refs.studentMenuTree)
      const ids = Array.from(new Set(adminChecked.checked.concat(studentChecked.checked)))
      this.$nextTick(() => this.setTreeCheckedKeys(ids))
    }
  }
}
</script>

<style scoped>
.tag-gap {
  margin: 2px 6px 2px 0;
}
.menu-auth-tools {
  align-items: center;
  display: flex;
  gap: 18px;
  margin-bottom: 10px;
}
.menu-auth-tree {
  background: #f8fbfd;
  border: 1px solid #e1e8f0;
  border-radius: 10px;
  max-height: 340px;
  overflow: auto;
  padding: 12px;
}
</style>
