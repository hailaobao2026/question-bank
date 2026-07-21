<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">权限标识管理</h2>
        <p class="muted">维护接口和按钮使用的权限标识字典，菜单管理中可绑定这些标识。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="open()">新增权限标识</el-button>
    </div>
    <div class="usage-panel">
      <div class="usage-title">
        <i class="el-icon-info" />
        <div>
          <strong>这里维护的是“权限字典”，不是页面菜单</strong>
          <span>新写一个模块时，先在这里登记唯一权限标识，再到菜单管理绑定到目录、页面菜单或按钮。</span>
        </div>
      </div>
      <div class="example-grid">
        <div class="example-card">
          <b>页面权限示例</b>
          <p><code>ORDER_MANAGE</code> / 订单管理 / 题库业务</p>
        </div>
        <div class="example-card">
          <b>按钮权限示例</b>
          <p><code>ORDER_EXPORT</code> / 订单导出 / 题库业务</p>
        </div>
      </div>
      <p class="usage-note">所属模块只用于分组展示，真正控制权限的是权限标识。页面地址在菜单管理中维护，这里不再重复填写。</p>
    </div>
    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="权限标识">
        <el-input v-model="filters.code" clearable placeholder="输入权限标识" @input="resetPage" />
      </el-form-item>
      <el-form-item label="权限名称">
        <el-input v-model="filters.name" clearable placeholder="输入权限名称" @input="resetPage" />
      </el-form-item>
      <el-form-item label="所属模块">
        <el-select v-model="filters.module" clearable filterable placeholder="全部模块" @change="resetPage">
          <el-option v-for="item in moduleOptions" :key="item" :label="item" :value="item" />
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
      <el-table-column prop="code" label="权限标识" width="180" />
      <el-table-column prop="name" label="权限名称" width="160" />
      <el-table-column prop="module" label="模块" width="130" />
      <el-table-column prop="description" label="说明" min-width="220" show-overflow-tooltip />
      <el-table-column prop="sortOrder" label="排序" width="90" />
      <el-table-column label="状态" width="100">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template slot-scope="{ row }">
          <el-button type="text" @click="open(row)">编辑</el-button>
          <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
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
    <el-dialog :visible.sync="visible" :title="form.id ? '编辑权限标识' : '新增权限标识'" width="560px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <div class="dialog-guide">
          <strong>填写建议：</strong>
          <span>权限标识用大写英文和下划线，例如 <code>QUESTION_EXPORT</code>。权限名称用中文，方便角色授权时识别。</span>
        </div>
        <el-form-item label="权限标识" prop="code"><el-input v-model="form.code" placeholder="如 ORDER_MANAGE" /></el-form-item>
        <el-form-item label="权限名称" prop="name"><el-input v-model="form.name" placeholder="请输入权限名称" /></el-form-item>
        <el-form-item label="所属模块" prop="module">
          <el-select v-model="form.module" filterable allow-create default-first-option placeholder="请选择或输入所属模块">
            <el-option v-for="item in moduleOptions" :key="item" :label="item" :value="item" />
          </el-select>
          <div class="field-help">模块只用于分组展示，例如“题库业务、系统管理、用户端功能、内容管理”。</div>
        </el-form-item>
        <el-form-item label="说明"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="form.sortOrder" :min="0" :max="9999" /></el-form-item>
        <el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="启用" inactive-text="停用" /></el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="visible=false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteFunction, fetchFunctions, saveFunction } from '../../api'

export default {
  data() {
    return {
      list: [],
      allFunctions: [],
      total: 0,
      defaultModules: ['题库业务', '系统管理', '用户端功能', '内容管理', 'AI 能力'],
      visible: false,
      form: {},
      filters: {
        code: '',
        name: '',
        module: '',
        status: ''
      },
      page: {
        current: 1,
        size: 10
      },
      rules: {
        code: [
          { required: true, message: '请输入权限标识', trigger: 'blur' },
          { pattern: /^[A-Z_]{2,64}$/, message: '只能输入大写字母和下划线', trigger: 'blur' }
        ],
        name: [{ required: true, message: '请输入权限名称', trigger: 'blur' }],
        module: [{ required: true, message: '请输入所属模块', trigger: 'blur' }]
      }
    }
  },
  created() {
    Promise.all([this.load(), this.loadOptions()])
  },
  computed: {
    moduleOptions() {
      const modules = new Set(this.defaultModules)
      this.allFunctions.forEach(item => {
        if (item.module) modules.add(item.module)
      })
      return Array.from(modules)
    }
  },
  methods: {
    async load() {
      const result = await fetchFunctions({ ...this.filters, current: this.page.current, size: this.page.size })
      this.list = result.records || []
      this.total = result.total || 0
      this.page.current = result.current || 1
    },
    async loadOptions() {
      this.allFunctions = await fetchFunctions()
    },
    open(row = {}) {
      this.form = { status: 1, sortOrder: 0, ...row }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { code: '', name: '', module: '', status: '' }
      this.resetPage()
    },
    async save() {
      await this.$refs.formRef.validate()
      const payload = { ...this.form, path: '' }
      await saveFunction(payload)
      this.$message.success('权限标识已保存')
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除权限标识 ${row.name}？`, '删除确认')
      await deleteFunction(row.id)
      this.$message.success('权限标识已删除')
      this.load()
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
.usage-title {
  align-items: flex-start;
  display: flex;
  gap: 12px;
}
.usage-title i {
  background: #eaf7f6;
  border-radius: 50%;
  color: #168f8a;
  flex: 0 0 32px;
  font-size: 16px;
  height: 32px;
  line-height: 32px;
  text-align: center;
}
.usage-title strong {
  color: #1f2d3d;
  display: block;
  font-size: 17px;
  margin-bottom: 4px;
}
.example-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 14px;
}
.example-card {
  background: #fff;
  border: 1px solid #e8eef5;
  border-radius: 10px;
  padding: 12px;
}
.example-card b {
  color: #1f2d3d;
}
.example-card p,
.usage-note {
  line-height: 1.7;
  margin: 8px 0 0;
}
.example-card code,
.dialog-guide code {
  background: #eef6ff;
  border-radius: 4px;
  color: #2f8fee;
  padding: 2px 5px;
}
.dialog-guide {
  background: #f4f9ff;
  border: 1px solid #dbeafe;
  border-radius: 10px;
  color: #526173;
  line-height: 1.7;
  margin: 0 0 18px 90px;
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
@media (max-width: 900px) {
  .example-grid {
    grid-template-columns: 1fr;
  }
  .dialog-guide {
    margin-left: 0;
  }
}
</style>
