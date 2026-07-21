<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">菜单管理</h2>
        <p class="muted">维护目录、菜单和按钮权限，角色授权时按菜单树分配。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="open()">新增菜单</el-button>
    </div>

    <div class="usage-panel">
      <div class="usage-head">
        <div>
          <strong>怎么用菜单权限</strong>
          <span>新增模块时，按“权限标识 -> 菜单 -> 角色授权”的顺序配置。</span>
        </div>
        <el-button type="text" icon="el-icon-key" @click="$router.push('/admin/permission-codes')">先去维护权限标识</el-button>
      </div>
      <div class="usage-steps">
        <div class="step-card">
          <b>1. 建权限标识</b>
          <p>例如新增订单页面，先建 <code>ORDER_MANAGE</code>，按钮可建 <code>ORDER_EXPORT</code>。</p>
        </div>
        <div class="step-card">
          <b>2. 绑定菜单</b>
          <p>页面入口选“菜单”，填写路由和组件；页面内操作选“按钮”，挂在对应菜单下面。</p>
        </div>
        <div class="step-card">
          <b>3. 角色授权</b>
          <p>到角色管理里勾选菜单树。用户登录后只会看到自己角色被授权的入口。</p>
        </div>
      </div>
      <div class="type-tips">
        <span><el-tag size="mini">目录</el-tag> 只做分组，不直接跳页面，路径和权限可留空。</span>
        <span><el-tag size="mini" type="success">菜单</el-tag> 页面入口，需要路由路径，建议绑定权限标识。</span>
        <span><el-tag size="mini" type="warning">按钮</el-tag> 不显示在左侧菜单，用来控制新增、删除、导出等操作。</span>
      </div>
    </div>

    <el-form class="filter-panel" inline>
      <el-form-item label="菜单名称">
        <el-input v-model="filters.name" clearable placeholder="输入菜单名称" />
      </el-form-item>
      <el-form-item label="菜单路径">
        <el-input v-model="filters.path" clearable placeholder="输入页面路径" />
      </el-form-item>
      <el-form-item label="端类型">
        <el-select v-model="filters.menuType" clearable placeholder="全部类型">
          <el-option label="管理端" value="ADMIN" />
          <el-option label="用户端" value="STUDENT" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="filters.status" clearable placeholder="全部状态">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table
      class="panel"
      :data="treeList"
      row-key="id"
      :tree-props="{ children: 'children' }"
      default-expand-all>
      <el-table-column prop="name" label="菜单名称" min-width="180">
        <template slot-scope="{ row }">
          <i :class="row.icon || 'el-icon-menu'" class="menu-icon-preview" />
          <span>{{ row.name }}</span>
        </template>
      </el-table-column>
      <el-table-column label="类型" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="kindTagType(row.menuKind)" size="small">{{ kindText(row.menuKind) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="path" label="路由路径" min-width="180" show-overflow-tooltip />
      <el-table-column prop="component" label="组件路径" min-width="180" show-overflow-tooltip />
      <el-table-column prop="icon" label="图标" width="170">
        <template slot-scope="{ row }">
          <span>{{ row.icon || 'el-icon-menu' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="权限标识" min-width="170">
        <template slot-scope="{ row }">{{ functionName(row.permissionCode) }}</template>
      </el-table-column>
      <el-table-column label="端类型" width="100">
        <template slot-scope="{ row }">{{ row.menuType === 'STUDENT' ? '用户端' : '管理端' }}</template>
      </el-table-column>
      <el-table-column prop="sortOrder" label="排序" width="90" />
      <el-table-column label="状态" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170" fixed="right">
        <template slot-scope="{ row }">
          <el-button type="text" @click="open(row)">编辑</el-button>
          <el-button type="text" @click="openChild(row)">新增</el-button>
          <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog :visible.sync="visible" :title="form.id ? '编辑菜单' : '新增菜单'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <div class="dialog-guide">
          <strong>{{ kindText(form.menuKind) }}怎么填：</strong>
          <span>{{ menuKindTip }}</span>
        </div>
        <el-form-item label="上级菜单">
          <el-select v-model="form.parentId" filterable placeholder="顶级菜单">
            <el-option label="顶级菜单" :value="0" />
            <el-option v-for="item in parentOptions" :key="item.id" :label="item.namePath" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="菜单类型" prop="menuKind">
          <el-radio-group v-model="form.menuKind">
            <el-radio-button label="DIR">目录</el-radio-button>
            <el-radio-button label="MENU">菜单</el-radio-button>
            <el-radio-button label="BUTTON">按钮</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="菜单名称" prop="name">
          <el-input v-model="form.name" placeholder="如 订单管理、订单导出" />
        </el-form-item>
        <el-form-item v-if="form.menuKind !== 'BUTTON'" label="路由路径" prop="path">
          <el-input v-model="form.path" placeholder="如 /admin/questions，目录可留空" />
        </el-form-item>
        <el-form-item v-if="form.menuKind === 'MENU'" label="组件路径">
          <el-input v-model="form.component" placeholder="如 admin/QuestionManage" />
        </el-form-item>
        <el-form-item label="图标类名">
          <el-input v-model="form.icon" placeholder="如 el-icon-document">
            <i slot="prefix" :class="form.icon || 'el-icon-menu'" />
          </el-input>
        </el-form-item>
        <el-form-item label="权限标识">
          <el-select v-model="form.permissionCode" clearable filterable placeholder="选择权限标识；没有就先去权限标识管理新增">
            <el-option v-for="item in functions" :key="item.code" :label="`${item.name}（${item.code}）`" :value="item.code" />
          </el-select>
          <div class="field-help">权限标识决定角色能否访问这个菜单或按钮。目录通常不用绑定，菜单和按钮建议绑定。</div>
        </el-form-item>
        <el-form-item label="端类型" prop="menuType">
          <el-radio-group v-model="form.menuType">
            <el-radio-button label="ADMIN">管理端</el-radio-button>
            <el-radio-button label="STUDENT">用户端</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sortOrder" :min="0" :max="9999" />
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
import { deleteMenu, fetchFunctionOptions, fetchMenus, saveMenu } from '../../api'

export default {
  data() {
    return {
      list: [],
      functions: [],
      filters: {
        name: '',
        path: '',
        menuType: '',
        status: ''
      },
      visible: false,
      form: {},
      rules: {
        name: [{ required: true, message: '请输入菜单名称', trigger: 'blur' }],
        path: [{ validator: (rule, value, callback) => {
          if (this.form.menuKind === 'MENU' && !value) callback(new Error('请输入路由路径'))
          else callback()
        }, trigger: 'blur' }],
        menuKind: [{ required: true, message: '请选择菜单类型', trigger: 'change' }],
        menuType: [{ required: true, message: '请选择端类型', trigger: 'change' }]
      }
    }
  },
  computed: {
    filteredList() {
      return this.list.filter(item => {
        const matchName = !this.filters.name || (item.name || '').includes(this.filters.name)
        const matchPath = !this.filters.path || (item.path || '').includes(this.filters.path)
        const matchType = !this.filters.menuType || item.menuType === this.filters.menuType
        const matchStatus = this.filters.status === '' || item.status === this.filters.status
        return matchName && matchPath && matchType && matchStatus
      })
    },
    treeList() {
      return this.buildTree(this.filteredList)
    },
    parentOptions() {
      return this.flattenTree(this.buildTree(this.list.filter(item => item.menuKind !== 'BUTTON')))
    },
    menuKindTip() {
      const tips = {
        DIR: '作为左侧导航里的分组使用，例如“系统管理”。一般只填名称、图标和排序。',
        MENU: '作为可以点击进入的页面使用，需要填写路由路径和组件路径，并绑定一个权限标识。',
        BUTTON: '作为页面里的操作权限使用，例如“新增、删除、导出”。按钮挂在页面菜单下，不需要路由和组件。'
      }
      return tips[this.form.menuKind] || tips.MENU
    }
  },
  async created() {
    await Promise.all([this.load(), this.loadFunctions()])
  },
  methods: {
    async load() {
      this.list = await fetchMenus()
    },
    async loadFunctions() {
      this.functions = await fetchFunctionOptions()
    },
    resetFilters() {
      this.filters = { name: '', path: '', menuType: '', status: '' }
    },
    open(row = {}) {
      this.form = {
        parentId: 0,
        name: '',
        path: '',
        component: '',
        icon: 'el-icon-menu',
        permissionCode: '',
        menuKind: 'MENU',
        menuType: 'ADMIN',
        sortOrder: 0,
        status: 1,
        ...row
      }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    openChild(row) {
      this.open({
        parentId: row.id,
        menuType: row.menuType,
        menuKind: row.menuKind === 'BUTTON' ? 'BUTTON' : 'MENU',
        sortOrder: 0,
        status: 1
      })
    },
    async save() {
      await this.$refs.formRef.validate()
      const { children, namePath, ...payload } = this.form
      await saveMenu(payload)
      this.$message.success('菜单已保存')
      this.visible = false
      await this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除菜单 ${row.name}？`, '删除确认')
      await deleteMenu(row.id)
      this.$message.success('菜单已删除')
      await this.load()
    },
    functionName(code) {
      if (!code) return '不限制'
      const item = this.functions.find(fn => fn.code === code)
      return item ? item.name : code
    },
    kindText(kind) {
      return { DIR: '目录', MENU: '菜单', BUTTON: '按钮' }[kind] || '菜单'
    },
    kindTagType(kind) {
      return { DIR: '', MENU: 'success', BUTTON: 'warning' }[kind] || 'success'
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
    flattenTree(list, prefix = '') {
      return list.reduce((all, item) => {
        const namePath = prefix ? `${prefix} / ${item.name}` : item.name
        return all.concat({ ...item, namePath }, this.flattenTree(item.children || [], namePath))
      }, [])
    }
  }
}
</script>

<style scoped>
.usage-panel {
  background: #f8fbfd;
  border: 1px solid #dfeaf5;
  border-radius: 14px;
  color: #526173;
  margin-bottom: 18px;
  padding: 18px;
}
.usage-head {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}
.usage-head strong {
  color: #1f2d3d;
  display: block;
  font-size: 17px;
  margin-bottom: 4px;
}
.usage-steps {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.step-card {
  background: #fff;
  border: 1px solid #e8eef5;
  border-radius: 10px;
  padding: 12px;
}
.step-card b {
  color: #1f2d3d;
}
.step-card p {
  line-height: 1.7;
  margin: 8px 0 0;
}
.step-card code {
  background: #eef6ff;
  border-radius: 4px;
  color: #2f8fee;
  padding: 2px 5px;
}
.type-tips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  line-height: 1.7;
  margin-top: 14px;
}
.dialog-guide {
  background: #f4f9ff;
  border: 1px solid #dbeafe;
  border-radius: 10px;
  color: #526173;
  line-height: 1.7;
  margin: 0 0 18px 100px;
  padding: 10px 12px;
}
.dialog-guide strong {
  color: #1f2d3d;
}
.field-help {
  color: #8a96a8;
  font-size: 12px;
  line-height: 1.6;
  margin-top: 6px;
}
.menu-icon-preview {
  color: #168f8a;
  font-size: 17px;
  margin-right: 8px;
}
@media (max-width: 900px) {
  .usage-head {
    align-items: flex-start;
    flex-direction: column;
  }
  .usage-steps {
    grid-template-columns: 1fr;
  }
  .dialog-guide {
    margin-left: 0;
  }
}
</style>
